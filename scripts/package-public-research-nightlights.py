#!/usr/bin/env python3
"""Package a separately approved research edition after all raster checks pass.

This command creates files, never uploads them. It preserves every prepared
geometry attribute and source flag. Approval records scope, not a new licence.
Supply --approval-sha256 from the reviewed approval file. Example complete
approval structure (replace each hash, path and scope with reviewed values):

{
  "approval_status": "approved_for_public_research_packaging",
  "approved_scope": "coarse_2004_reference_research_only",
  "edition_id": "historical-pc-delhi-2004-coarse-research",
  "prepared_geometry_sha256": "<64 hexadecimal characters>",
  "geometry_review_sha256": "<64 hexadecimal characters>",
  "source_manifest_sha256": "<64 hexadecimal characters>",
  "evidence": [{"path": "review/independent-review.json", "sha256": "<64 hexadecimal characters>"}],
  "license_scope": {
    "boundary": "Original source terms retained; archive licence undocumented.",
    "nightlights": "Source-specific EOG, Li and Chen terms and attribution retained.",
    "reference_maps": "References only; no source maps or images in this package.",
    "publication_basis": "Explicitly authorised coarse research edition, with limitations retained.",
    "grants_new_license": false,
    "source_terms_resolved": false
  }
}

Evidence paths may be absolute or relative to the approval file. Review evidence
paths are relative to the review file. Public records retain basenames and hashes,
not absolute workstation paths. This release contract is 115 annual sources and
January through October 2026 plus their partial-year composite, checked for every
region. Larger editions need full independent checks, not merely sampled regions.
"""

import argparse
import calendar
from datetime import date
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlparse

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from constituency_data import ROOT, digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def pin(path, expected):
    require(bool(re.fullmatch(r'[0-9a-f]{64}', expected)), f'Invalid SHA256: {path}')
    require(digest(path) == expected, f'Hash mismatch: {path}')


def check_evidence(records, parent):
    require(isinstance(records, list) and bool(records), 'Independent evidence is required')
    seen = set()
    for record in records:
        path = Path(record['path'])
        if not path.is_absolute():
            path = parent / path
        pin(path, record['sha256'])
        require(str(path.resolve()) not in seen, 'Duplicate evidence file')
        seen.add(str(path.resolve()))


def public_record(value):
    if isinstance(value, dict):
        return {key: public_record(item) for key, item in value.items()}
    if isinstance(value, list):
        return [public_record(item) for item in value]
    if isinstance(value, str) and (re.match(r'^[A-Za-z]:[\\/]', value) or value.startswith('/')):
        return value.replace('\\', '/').rsplit('/', 1)[-1]
    return value


def equal_columns(left, right, columns):
    require(len(left) == len(right), 'Row count changed')
    for col in columns:
        a, b = left[col].reset_index(drop=True), right[col].reset_index(drop=True)
        if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
            require(np.allclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float),
                                rtol=1e-12, atol=1e-8, equal_nan=True), f'Numeric values changed: {col}')
        else:
            # Empty strings and null values share the documented empty CSV cell.
            def text_values(series):
                return series.astype('string').replace('', pd.NA).fillna('<EMPTY>').tolist()
            require(text_values(a) == text_values(b), f'Metadata or flag changed: {col}')


def check_geometry_metadata(table, geometry):
    columns = [col for col in geometry.columns if col != 'geometry']
    require(set(columns).issubset(table.columns), 'Prepared geometry metadata missing from panel')
    # Preserve original panel row order, including multiple years for one region.
    expected = geometry.drop(columns='geometry').set_index('region_id', drop=False).loc[table.region_id].reset_index(drop=True)
    equal_columns(expected, table.reset_index(drop=True), columns)


def check_independent(checks, table, regions):
    require(len(checks) == len(regions), 'Every region needs exactly one independent check')
    ids = [item['region_id'] for item in checks]
    require(len(set(ids)) == len(ids) and set(ids) == set(regions), 'Independent check region mismatch')
    rows = table.set_index('region_id')
    for check in checks:
        require(check['unexplained_differences'] == 0, 'Independent pixel check failed')
        require(np.isclose(rows.loc[check['region_id'], 'sum'], check['production_sum'],
                           rtol=1e-12, atol=1e-8, equal_nan=True), 'Panel sum differs from checked production sum')


def projected_roundtrip_diagnostics(original, reread, tolerance=0.001, geographic_identity_verified=False):
    """Measure roundtrip differences using guarded diagnostic copies only.

    A valid geographic polygon can acquire a microscopic self-touch during
    projection. Never replace the published geometry with these metric copies.
    Geographic validity and coordinate agreement must be checked separately.
    """
    require(len(original) == len(reread), 'Projected geometry count changed')
    differences, diagnostics = [], []
    for first, second in zip(original, reread):
        # If valid geographic inputs were byte-identical before projection,
        # identical metric copies prove a zero roundtrip change without a
        # topology operation on a potentially self-touching projected copy.
        # This flag is set only after geographic validity and WKB checks below.
        if geographic_identity_verified and first.wkb == second.wkb:
            detail = {'comparison_basis': 'identical_valid_geographic_coordinates'}
            for label, geometry in [('original', first), ('readback', second)]:
                detail[label] = {'valid_before': bool(geometry.is_valid),
                                 'validity_reason': shapely.is_valid_reason(geometry),
                                 'diagnostic_cleanup_applied': False,
                                 'diagnostic_cleanup_area_delta_m2': 0.0}
            differences.append(0.0)
            diagnostics.append(detail)
            continue
        pair, detail = [], {}
        for label, geometry in [('original', first), ('readback', second)]:
            valid = bool(geometry.is_valid)
            metric = geometry if valid else shapely.make_valid(geometry)
            delta = abs(metric.area-geometry.area)
            require(metric.is_valid and np.isfinite(delta) and delta < tolerance,
                    f'{label}: projected diagnostic cleanup exceeds tolerance')
            detail[label] = {'valid_before':valid, 'validity_reason':shapely.is_valid_reason(geometry),
                             'diagnostic_cleanup_area_delta_m2':float(delta)}
            pair.append(metric)
        difference = pair[0].symmetric_difference(pair[1]).area
        require(np.isfinite(difference) and difference < tolerance,
                'GeoJSON projected area difference exceeds tolerance')
        differences.append(float(difference))
        diagnostics.append(detail)
    return differences, diagnostics


def write_checked_panel(package, table, entry, product, output, release_url):
    records = package.write_panel(table, entry, product, output, release_url)
    for record in records:
        path = output / record['file']
        if path.suffix == '.parquet':
            reread = pd.read_parquet(path)
            pd.testing.assert_frame_equal(table.reset_index(drop=True), reread.reset_index(drop=True))
        else:
            string_cols = {c: str for c in table if not pd.api.types.is_numeric_dtype(table[c])}
            reread = pd.read_csv(path, dtype=string_cols, keep_default_na=False, na_values=[''])
            equal_columns(table, reread, table.columns)
        pin(path, record['sha256'])
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ['build', 'geometry-review', 'approval', 'raster-cache', 'monthly-source', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--approval-sha256', required=True)
    parser.add_argument('--release-url', required=True)
    args = parser.parse_args()
    require(__debug__, 'Do not run this verification command with Python optimisation enabled')
    require(not args.output.exists(), 'Use a new output directory; existing releases are never overwritten')
    url = urlparse(args.release_url)
    require(url.scheme == 'https' and bool(url.netloc) and not url.query and not url.fragment,
            'A complete HTTPS release-asset base URL is required')
    pin(args.approval, args.approval_sha256)
    approval = read_json(args.approval)
    require(approval['approval_status'] == 'approved_for_public_research_packaging', 'Explicit research-scope approval required')
    pin(args.geometry_review, approval['geometry_review_sha256'])
    review = read_json(args.geometry_review)
    require(review['checks_passed'] is True, 'Geometry review has not passed')
    require(bool(approval['approved_scope']) and approval['approved_scope'] == review['accepted_scope'], 'Research scope mismatch')
    check_evidence(approval['evidence'], args.approval.parent)
    check_evidence(review['independent_evidence'], args.geometry_review.parent)
    terms = approval['license_scope']
    for field in ['boundary', 'nightlights', 'reference_maps', 'publication_basis']:
        require(isinstance(terms[field], str) and bool(terms[field].strip()), f'Missing source-specific terms: {field}')
    require(terms['grants_new_license'] is False, 'Research approval cannot grant a new source licence')
    require(isinstance(terms['source_terms_resolved'], bool), 'Record source-terms uncertainty explicitly')
    entry = read_json(args.build / 'boundary-build.json')['edition']
    eid = entry['id']
    require(eid == approval['edition_id'], 'Approval is for another edition')
    require(bool(entry['license']) and bool(entry['caution']), 'Source terms and scope caution are mandatory')
    geometry = args.build / 'geometry' / entry['prepared_file']
    expected = {eid: approval['prepared_geometry_sha256']}
    pin(geometry, expected[eid])
    require(review['prepared_geometry_sha256'] == expected[eid] == entry['prepared_sha256'], 'Geometry pins disagree')
    pin(args.build / 'monthly-geometry' / entry['prepared_file'], expected[eid])
    frame = gpd.read_parquet(geometry)
    require(frame.crs.to_epsg() == 4326 and bool(frame.is_valid.all()) and not frame.is_empty.any(), 'Invalid prepared geometry')
    regions = frame.region_id.tolist()
    n = len(regions)
    require(n == entry['rows'] and len(set(regions)) == n > 0, 'Unexpected or duplicate regions')
    require(frame.fixed_boundary_series.eq(True).all() and frame.verified_election_year.eq(2004).all(), 'Unexpected fixed historical identity')
    manifest_path = ROOT / 'data/remote-sensing/nightlights-boundaries/sources.json'
    pin(manifest_path, approval['source_manifest_sha256'])
    manifest = read_json(manifest_path)
    manifest_keys = [(i['series'], i['year'], i.get('satellite', '')) for i in manifest]
    require(len(manifest_keys) == len(set(manifest_keys)) == 115, 'Expected 115 unique annual products')
    require({s: sum(i['series'] == s for i in manifest) for s in ['dmsp', 'viirs', 'dmsp_like', 'viirs_like']} ==
            {'dmsp': 34, 'viirs': 14, 'dmsp_like': 33, 'viirs_like': 34}, 'Annual product coverage changed')
    spec = importlib.util.spec_from_file_location('package', ROOT / 'scripts/package-nightlights-editions.py')
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    tables, annual_checks, audit_hashes, coverage_pins = {}, [], {}, {}
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        folder = args.build / 'annual' / name
        audit = read_json(folder / 'validation.json')
        require(audit['manifest_item'] == item and audit['boundary_sha256'] == expected, f'Annual input mismatch: {name}')
        pin(ROOT / 'scripts/build-nightlights-editions.py', audit['code_sha256'])
        pin(ROOT / 'scripts/constituency_data.py', audit['shared_code_sha256'])
        path = folder / f'{eid}.parquet'
        pin(path, audit['panels_sha256'][eid])
        table = pd.read_parquet(path)
        package.require_table(table, ['region_id', 'year', 'satellite'], regions)
        require(len(table) == n, f'Annual row count mismatch: {name}')
        require(table.year.eq(item['year']).all() and table.series.eq(item['series']).all() and
                table.satellite.eq(item.get('satellite', '')).all(), f'Annual identity mismatch: {name}')
        require(table.source_status.eq(item['source_status']).all(), f'Source status changed: {name}')
        check_geometry_metadata(table, frame)
        checks = audit['independent_checks'][eid]
        check_independent(checks, table, regions)
        if item['series'] == 'viirs':
            cov = audit['observation_coverage']
            require(cov['applied'] is True and cov['rule'] == 'cf_cvg > 0, finite and unmasked', 'Native VIIRS coverage mask missing')
            pin(ROOT / 'scripts/mask-boundary-viirs.py', cov['code_sha256'])
            pin(args.raster_cache / 'verified-coverage' / cov['mask_file'], cov['mask_sha256'])
            coverage_pins[str(item['year'])] = cov
        annual_checks.append({'series': item['series'], 'year': item['year'], 'satellite': item.get('satellite', ''), 'checks': checks})
        audit_hashes[name] = digest(folder / 'validation.json')
        tables.setdefault(item['series'], []).append(table)
    annual_count = sum(len(item['checks']) for item in annual_checks)
    require(annual_count == 115*n, 'Incomplete annual independent checks')
    combined = {s: pd.concat(parts, ignore_index=True).sort_values(['region_id', 'year', 'satellite']) for s, parts in tables.items()}
    expected_years = {'dmsp': (1992,2013), 'viirs': (2012,2025), 'dmsp_like': (1992,2024), 'viirs_like': (1992,2025)}
    for series, (first, last) in expected_years.items():
        require(set(combined[series].year) == set(range(first,last+1)), f'Missing source years: {series}')
        expected_rows = {(region, item['year'], item.get('satellite','')) for region in regions for item in manifest if item['series']==series}
        require(set(zip(combined[series].region_id,combined[series].year,combined[series].satellite)) == expected_rows,
                f'Missing satellite-year rows: {series}')
    monthly_dir = args.build / 'monthly-panels'
    monthly = read_json(monthly_dir / 'validation.json')
    require(monthly['boundary_sha256'] == expected, 'Monthly geometry mismatch')
    pin(ROOT / 'scripts/build-viirs-partial-year.py', monthly['code_sha256'])
    pin(ROOT / 'scripts/constituency_data.py', monthly['shared_code_sha256'])
    months = [f'2026-{m:02}' for m in range(1,11)]
    require(monthly['months'] == months and monthly['partial_year'] is True, 'Expected explicitly partial January-October 2026')
    require(monthly['negative_observed_radiance'] == 'retained', 'Observed negative radiance must be retained')
    require(monthly['independent_temporal_checks']['differing_values'] == 0 and
            monthly['independent_temporal_checks']['sampled_pixels'] > 0, 'Independent temporal check failed')
    require([s['month'] for s in monthly['sources']] == months, 'Monthly source coverage mismatch')
    for source in monthly['sources']:
        pin(args.monthly_source / source['file'], source['sha256'])
        require(source['differing_pixel_bits'] == 0 and source['bands'] == ['avg_rad','cf_cvg'], 'Monthly source verification failed')
    monthly_tables = {}
    for product in ['viirs-monthly-2026','viirs-partial-2026']:
        path = monthly_dir / f'{eid}_{product}.parquet'
        pin(path, monthly['panels_sha256'][path.name])
        table = pd.read_parquet(path)
        is_monthly = 'monthly' in product
        package.require_table(table, ['region_id','month' if is_monthly else 'year'], regions)
        require(len(table) == n*(10 if is_monthly else 1) and table.year.eq(2026).all() and table.partial_year.eq(True).all(), 'Monthly row/flag mismatch')
        check_geometry_metadata(table, frame)
        if is_monthly:
            require(set(table.month)==set(months), 'Monthly dates missing')
            for source in monthly['sources']:
                part=table[table.month.eq(source['month'])]
                end=source['month']+f"-{calendar.monthrange(2026,int(source['month'][-2:]))[1]}"
                require(len(part)==n and part.source_file_sha256.eq(source['sha256']).all() and
                        part.period_start.eq(source['month']+'-01').all() and part.period_end.eq(end).all(), 'Monthly dates/source hash mismatch')
                require(part.source_status.eq('VIIRS monthly V1 vcmslcfg, not annual background-masked').all(), 'Monthly source label changed')
        else:
            require(table.period_start.eq('2026-01-01').all() and table.period_end.eq('2026-10-31').all() and
                    table.months_count.eq(10).all() and table.months_included.eq(','.join(months)).all(), 'Partial-year date coverage incorrect')
            require(table.weighting.eq('cloud-free-observation-weighted mean per pixel').all(), 'Partial-year weighting incorrect')
            require(table.source_status.eq('VIIRS monthly V1 vcmslcfg partial-year composite, not an annual product').all(), 'Partial-year source label changed')
            require((table.pixels_with_all_months<=table.valid_pixels).all() and table.months_observed_min.between(1,10).all(), 'Partial-year observation counts invalid')
        monthly_tables[product]=table
    require(set(monthly['independent_checks']) == set(months+['partial-year']), 'Expected ten month checks and one partial-year check')
    monthly_checks=[]
    for period, entries in monthly['independent_checks'].items():
        require(set(entries)=={eid}, 'Unexpected edition in monthly independent checks')
        table=monthly_tables['viirs-partial-2026'] if period=='partial-year' else monthly_tables['viirs-monthly-2026'].loc[lambda x:x.month.eq(period)]
        check_independent(entries[eid],table,regions)
        monthly_checks.append({'period':period,'checks':entries[eid]})
    monthly_count=sum(len(item['checks']) for item in monthly_checks)
    require(monthly_count == 11*n, 'Incomplete monthly independent checks')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='research-package-',dir=args.output.parent) as temporary:
        output=Path(temporary)/'package'
        output.mkdir()
        files=[]
        common=[c for c in frame.columns if c!='geometry']+['year']
        for product in ['dmsp','viirs','harmonized']:
            if product=='harmonized':
                parts=[]
                for series in ['dmsp_like','viirs_like']:
                    part=combined[series].drop(columns=['series','satellite','period'])
                    parts.append(part.rename(columns={c:series+'_'+c for c in part if c not in common}))
                table=parts[0].merge(parts[1],on=common,how='outer',validate='one_to_one').sort_values(['region_id','year'])
                require(len(table)==34*n and table.loc[table.year.eq(2025),'dmsp_like_sum'].isna().all(), 'Harmonized coverage mismatch')
                check_geometry_metadata(table,frame)
            else:
                table=combined[product]
            files.extend(write_checked_panel(package,table,entry,product,output,args.release_url.rstrip('/')))
        for product, table in monthly_tables.items():
            files.extend(write_checked_panel(package,table,entry,product,output,args.release_url.rstrip('/')))
        frame.to_parquet(output/f'{eid}.parquet',index=False)
        frame.to_file(output/f'{eid}.geojson',driver='GeoJSON')
        pd.testing.assert_frame_equal(frame,gpd.read_parquet(output/f'{eid}.parquet'))
        reread=gpd.read_file(output/f'{eid}.geojson')
        equal_columns(frame,reread,[c for c in frame if c!='geometry'])
        require(frame.crs.to_epsg()==reread.crs.to_epsg()==4326 and frame.is_valid.all() and
                reread.is_valid.all(), 'Geographic source or GeoJSON readback is invalid')
        require(all(a.equals_exact(b,1e-12) for a,b in zip(frame.geometry,reread.geometry)), 'GeoJSON coordinate roundtrip changed')
        differences, projection_checks=projected_roundtrip_diagnostics(
            frame.to_crs(6933).geometry, reread.to_crs(6933).geometry,
            geographic_identity_verified=all(a.wkb == b.wkb for a,b in zip(frame.geometry,reread.geometry)))
        boundaries=[{'file':f'{eid}.{ext}','sha256':digest(output/f'{eid}.{ext}'),'rows':n,
                     'url':args.release_url.rstrip('/')+f'/{eid}.{ext}'} for ext in ['parquet','geojson']]
        report={'checked_on':date.today().isoformat(),'publication_status':'verified_research_package_not_uploaded',
                'research_scope':approval['approved_scope'],'exact_or_certified_boundary_claim':False,
                'code_sha256':digest(__file__),'approval_sha256':args.approval_sha256,
                'geometry_review_sha256':digest(args.geometry_review),'geometry_review':public_record(review),
                'boundary_edition':entry,'source_manifest_sha256':digest(manifest_path),
                'independent_annual_polygon_checks':annual_count,'independent_monthly_and_partial_checks':monthly_count,
                'annual_checks':annual_checks,'annual_audits_sha256':audit_hashes,
                'native_viirs_coverage_masks':coverage_pins,'monthly_checks':monthly_checks,
                'monthly_audit_sha256':digest(monthly_dir/'validation.json'),
                'csv_parquet_all_columns_roundtrip':'passed','geometry_metadata_and_source_flags':'preserved',
                'geojson_coordinate_tolerance_degrees':1e-12,'geojson_symmetric_difference_m2':differences,
                'projected_roundtrip_diagnostics':projection_checks,
                'license_scope':terms,'unchanged_editions_rebuilt':0,'files':files,'boundaries':boundaries}
        for filename, value in [('verification.json',report),('geometry-verification.json',public_record(review)),
                                ('research-scope-approval.json',public_record(approval)),('downloads.json',files),
                                ('boundary-downloads.json',boundaries),('sources.json',manifest)]:
            (output/filename).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
        (output/'SOURCE_TERMS.md').write_text('# Source terms and research scope\n\n'+entry['caution']+'\n\n'+
            '\n\n'.join(f'{label}: {terms[key]}'for key,label in [('boundary','Boundaries'),('nightlights','Nightlights'),
                ('reference_maps','Reference maps'),('publication_basis','Publication scope')])+
            '\n\nThis package grants no new license. Source terms resolved: '+str(terms['source_terms_resolved']).lower()+'.\n',encoding='utf-8')
        sums=''.join(f'{digest(p)}  {p.name}\n'for p in sorted(output.iterdir()) if p.is_file())
        (output/'SHA256SUMS.txt').write_text(sums,encoding='utf-8')
        for line in sums.splitlines():
            checksum,filename=line.split('  ',1)
            pin(output/filename,checksum)
        # The final directory appears only after all checks and roundtrips pass.
        output.rename(args.output)
    print(json.dumps({'output':str(args.output),'edition':eid,'regions':n,'annual_checks':annual_count,
                      'monthly_checks':monthly_count,'publication_status':'verified_research_package_not_uploaded'}))


if __name__=='__main__':
    main()
