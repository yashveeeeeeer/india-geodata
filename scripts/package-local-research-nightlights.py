"""Export checked local panels without creating public download links or approval."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil

import geopandas as gpd
import numpy as np
import pandas as pd

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--geometry-review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('package', ROOT / 'scripts/package-nightlights-editions.py')
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    entry = json.loads((args.build / 'boundary-build.json').read_text(encoding='utf-8'))['edition']
    eid = entry['id']
    geometry = args.build / 'geometry' / entry['prepared_file']
    expected = {eid: digest(geometry)}
    review = json.loads(args.geometry_review.read_text(encoding='utf-8'))
    assert review['checks_passed'] and review['prepared_geometry_sha256'] == expected[eid]
    assert expected[eid] == entry['prepared_sha256']
    frame = gpd.read_parquet(geometry)
    assert frame.is_valid.all() and frame.crs.to_epsg() == 4326 and not frame.is_empty.any()
    regions = frame.region_id.tolist()
    n = len(regions)
    assert len(set(regions)) == n > 0
    manifest = json.loads((ROOT / 'data/remote-sensing/nightlights-boundaries/sources.json').read_text(encoding='utf-8'))
    tables, annual_checks, audit_hashes = {}, [], {}
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        folder = args.build / 'annual' / name
        audit = json.loads((folder / 'validation.json').read_text(encoding='utf-8'))
        assert audit['manifest_item'] == item and audit['boundary_sha256'] == expected
        assert audit['code_sha256'] == digest(ROOT / 'scripts/build-nightlights-editions.py')
        assert audit['shared_code_sha256'] == digest(ROOT / 'scripts/constituency_data.py')
        assert digest(folder / f'{eid}.parquet') == audit['panels_sha256'][eid]
        table = pd.read_parquet(folder / f'{eid}.parquet')
        package.require_table(table, ['region_id', 'year', 'satellite'], regions)
        assert table.year.eq(item['year']).all() and table.series.eq(item['series']).all()
        assert table.satellite.eq(item.get('satellite', '')).all()
        assert table.fixed_boundary_series.all() and table.verified_election_year.eq(2004).all()
        checks = audit['independent_checks'][eid]
        assert {c['region_id'] for c in checks} == set(regions)
        for check in checks:
            assert check['unexplained_differences'] == 0
            assert np.isclose(table.set_index('region_id').loc[check['region_id'], 'sum'],
                              check['production_sum'], rtol=1e-12, atol=1e-8, equal_nan=True)
        if item['series'] == 'viirs':
            assert audit['observation_coverage']['applied']
            assert audit['observation_coverage']['code_sha256'] == digest(ROOT / 'scripts/mask-boundary-viirs.py')
        annual_checks.append({'series':item['series'], 'year':item['year'], 'satellite':item.get('satellite',''), 'checks':checks})
        audit_hashes[name] = digest(folder / 'validation.json')
        tables.setdefault(item['series'], []).append(table)
    assert len(annual_checks) == 115
    combined = {s:pd.concat(parts, ignore_index=True).sort_values(['region_id','year','satellite']) for s,parts in tables.items()}
    common = [c for c in frame.columns if c != 'geometry'] + ['year']
    args.output.mkdir(parents=True, exist_ok=True)
    files = []
    def checked_metadata(table):
        result = table.copy()
        if 'review_status' in result:
            result['review_status'] = 'local_geometry_and_raster_checks_passed'
        return result
    for product in ['dmsp', 'viirs', 'harmonized']:
        if product == 'harmonized':
            parts = []
            for series in ['dmsp_like', 'viirs_like']:
                part = combined[series].drop(columns=['series','satellite','period'])
                parts.append(part.rename(columns={c:series+'_'+c for c in part if c not in common}))
            table = parts[0].merge(parts[1], on=common, how='outer', validate='one_to_one').sort_values(['region_id','year'])
            assert len(table) == 34*n and table.loc[table.year.eq(2025),'dmsp_like_sum'].isna().all()
        else:
            table = combined[product]
            assert len(table) == n*{'dmsp':34,'viirs':14}[product]
        files.extend(package.write_panel(checked_metadata(table), entry, product, args.output, ''))
    monthly_dir = args.build / 'monthly-panels'
    monthly = json.loads((monthly_dir/'validation.json').read_text(encoding='utf-8'))
    assert monthly['boundary_sha256'] == expected
    assert monthly['code_sha256'] == digest(ROOT / 'scripts/build-viirs-partial-year.py')
    assert monthly['shared_code_sha256'] == digest(ROOT / 'scripts/constituency_data.py')
    assert monthly['months'] == [f'2026-{m:02}' for m in range(1,11)]
    assert monthly['partial_year'] and monthly['independent_temporal_checks']['differing_values'] == 0
    monthly_checks = []
    for period, entries in monthly['independent_checks'].items():
        checks = entries[eid]
        assert {c['region_id'] for c in checks} == set(regions)
        assert all(c['unexplained_differences'] == 0 for c in checks)
        monthly_checks.append({'period':period,'checks':checks})
    assert len(monthly_checks) == 11
    for product in ['viirs-monthly-2026','viirs-partial-2026']:
        path = monthly_dir/f'{eid}_{product}.parquet'
        assert digest(path) == monthly['panels_sha256'][path.name]
        table = pd.read_parquet(path)
        package.require_table(table, ['region_id','month' if 'monthly' in product else 'year'], regions)
        assert len(table) == n*(10 if 'monthly' in product else 1)
        assert table.year.eq(2026).all() and table.partial_year.all() and table.period_end.max() == '2026-10-31'
        files.extend(package.write_panel(checked_metadata(table), entry, product, args.output, ''))
    for record in files:
        del record['url']
    exported = checked_metadata(frame)
    exported.to_parquet(args.output/f'{eid}.parquet', index=False)
    exported.to_file(args.output/f'{eid}.geojson', driver='GeoJSON')
    reread = gpd.read_file(args.output/f'{eid}.geojson')
    assert len(frame) == len(reread) and all(a.equals_exact(b,1e-12) for a,b in zip(frame.geometry,reread.geometry))
    format_difference = [a.symmetric_difference(b).area for a,b in zip(frame.to_crs(6933).geometry,reread.to_crs(6933).geometry)]
    assert max(format_difference) < 0.001
    report = {'checked_on':'2026-11-29','publication_status':'local_research_files_only',
              'code_sha256':digest(__file__),'geometry_review':review,'boundary_edition':entry,
              'independent_annual_polygon_checks':115*n,'independent_monthly_and_partial_checks':11*n,
              'annual_checks':annual_checks,'annual_audits_sha256':audit_hashes,'monthly_checks':monthly_checks,
              'monthly_audit_sha256':digest(monthly_dir/'validation.json'),
              'csv_parquet_roundtrip':'passed','geojson_coordinate_tolerance_degrees':1e-12,
              'geojson_symmetric_difference_m2':format_difference,
              'metadata_corrections':{'review_status':'Updated stale candidate label in exported files only after completed local geometry and raster checks. Source geometry and cached raster builds are unchanged.'} if 'review_status' in frame else {},
              'unchanged_editions_rebuilt':0,'files':files,'source_terms_resolved':False}
    (args.output/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(args.geometry_review, args.output/'geometry-verification.json')
    (args.output/'SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(args.output.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['publication_status','independent_annual_polygon_checks','independent_monthly_and_partial_checks','csv_parquet_roundtrip']}))


if __name__ == '__main__':
    main()
