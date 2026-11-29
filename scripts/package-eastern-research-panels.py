#!/usr/bin/env python3
"""Package previously verified Almora/Nainital statistics without boundary geometry.

This command checks pinned local inputs and copies existing tables unchanged.
It neither recalculates rasters nor publishes files. The reviewed map trace,
source images and geometry remain local. Use a new --output directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
EDITION = 'historical-pc-eastern-uttaranchal-2004-research'
TAG = 'historical-pc-eastern-panels-2026-11'
PREPARED = 'd26b5dede296ceadf1e8f7eed31a778a8887d42b7bed878ef10c4f5dfc5d850d'
EXPORTED = 'bf6b480062e89c2c25e2599c0e3f65442576bf078cdb2c273fad59d2571fbd60'
LOCAL_CHECK = 'ec74c37502d2de2be66d0debeacf70e2fda19850c6d9c60ac51d1ecf4e8f7b0a'
GEOMETRY_CHECK = '4e5c39a5fec398bbf801e8847fe9585f121176ce3795274b4c883586f906aec4'
RASTER_CHECK = '4cc847d1e2ac6536a1598ed126158c7de9902520460e4b2a7b054f40b16bc6fa'
METHOD_PINS = {
    'package-local-research-nightlights.py': 'c9fa7864c723c8550b212f5bdd6ae02d2358cbfd42672381a5e6f1bd890ced53',
    'verify-research-nightlights.py': '3b5e130cc807f04899a0d3f2614b45a27ff01ccc89dc6f94cc3baa554bbddd90',
}
GEOMETRY_METHOD = '51c52414c875b40a0780aa93139d3bfb2d2caf85e37287cb5f8abd7b1cebe267'
PINS = {
    'dmsp': (68, '3964c24f3d9369a75025a415db04dc6b0c24e80840fb477d5be5973cc73763d1', '6f0606fc40e6bf2c6af4ac78f237b32b7f1353c3fa281da9cde30da203fae46c'),
    'viirs': (28, '58086847967aebb9b235b3fa07e8b809b655df1d8d83fb272bc48fa59bae5ef5', '313508d35d0e8a2e8c4fd9e0d2dbc7814a978224ea414483de273fa7cbc567e2'),
    'harmonized': (68, '3fb28673be534add32be8e4de7b38d7590a15b59ce4d8371f97cdbc986f247c7', 'f416fb62d8fa1d1ea0b3611961a12fcee8362caed57678c560d2dd197752e5f7'),
    'viirs-monthly-2026': (20, 'ef7bf741e2baa7b3049f92ef0e532871940b83172167914478d7465d3eac8a19', 'f44afe0d4ff09523a6f541965310a5acf72a6869f46da46510907210d61c3346'),
    'viirs-partial-2026': (2, '709d7ec0b0c51a240970c7101cbf087231304572a0256c7bd4cdc8586d6303eb', 'fe1cd7e44916ae8da01842297d9ed006b31bc86e7ddaa8a5b98e3337e13b954d'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path, expected):
    require(digest(path) == expected, f'Input checksum mismatch: {Path(path).name}')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def equal_columns(left, right):
    require(list(left.columns) == list(right.columns), 'Column order changed')
    require(len(left) == len(right), 'Row count changed')
    for col in left:
        a, b = left[col], right[col]
        if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
            require(np.allclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float),
                                rtol=1e-12, atol=1e-8, equal_nan=True), f'Numeric round trip: {col}')
        else:
            norm = lambda s: s.astype('string').replace('', pd.NA).fillna('<EMPTY>').tolist()
            require(norm(a) == norm(b), f'Text round trip: {col}')


def read_pair(folder, product):
    name = f'nightlights_{EDITION}_{product}'
    parquet = folder / (name + '.parquet')
    csv = folder / (name + '.csv')
    rows, csv_hash, parquet_hash = PINS[product]
    pin(csv, csv_hash)
    pin(parquet, parquet_hash)
    table = pd.read_parquet(parquet)
    require(len(table) == rows, 'Unexpected table length')
    require('geometry' not in table and b'geo' not in (pq.read_metadata(parquet).metadata or {}),
            'Geometry must not be distributed in this package')
    require(not any(c.lower() in {'wkt', 'wkb', 'coordinates', 'trace'} for c in table),
            'Unexpected spatial data column')
    string_cols = {c: str for c in table if not pd.api.types.is_numeric_dtype(table[c])}
    reread = pd.read_csv(csv, dtype=string_cols, keep_default_na=False, na_values=[''])
    equal_columns(table, reread)
    require(table.boundary_edition.eq(EDITION).all(), 'Wrong boundary edition')
    require(table.fixed_boundary_series.eq(True).all(), 'Fixed geography flag missing')
    require(set(table.pc_name) == {'Almora', 'Nainital'}, 'Unexpected seats')
    return table


def compare_metrics(row, check, prefix=''):
    for metric in ['grid_pixels', 'valid_pixels', 'sum', 'mean', 'max', 'sum_gt7', 'lit_share_gt7']:
        if metric in check:
            require(np.isclose(float(row[prefix + metric]), float(check[metric]),
                               rtol=1e-10, atol=1e-7, equal_nan=True),
                    f'Independent audit mismatch: {check["region_id"]}, {metric}')


def check_fresh_audit(audit, tables):
    require(audit['status'] == 'passed_for_reviewed_fixed_research_footprints', 'Fresh audit failed')
    require(audit['geometry']['prepared_geometry_sha256'] == PREPARED, 'Fresh audit geometry mismatch')
    require(audit['geometry']['annual_monthly_geometry_identical'] is True and
            audit['unchanged_geometry_across_all_products'] is True, 'Inconsistent audited geometry')
    require(audit['script_sha256'] == METHOD_PINS['verify-research-nightlights.py'], 'Audit method mismatch')
    require(audit['annual_source_count'] == 115 and audit['annual_polygon_checks'] == 230 and
            audit['monthly_and_partial_polygon_checks'] == 22, 'Incomplete fresh audit')
    seen = set()
    for check in audit['annual_checks']:
        match = re.fullmatch(r'(dmsp_like|viirs_like|dmsp|viirs)_(\d{4})_(.*)', check['source'])
        require(match is not None, 'Unknown annual audit source')
        series, year, satellite = match.groups()
        key = (check['source'], check['region_id'])
        require(key not in seen, 'Duplicate annual audit')
        seen.add(key)
        harmonized = series.endswith('_like')
        table = tables['harmonized' if harmonized else series]
        select = table.region_id.eq(check['region_id']) & table.year.eq(int(year))
        if not harmonized:
            select &= table.satellite.fillna('').eq(satellite)
        rows = table.loc[select]
        require(len(rows) == 1, 'Annual audit key does not identify one output row')
        compare_metrics(rows.iloc[0], check, series + '_' if harmonized else '')
    require(len(seen) == 230, 'Annual audit records missing')
    seen = set()
    for check in audit['monthly_checks']:
        period = check['period']
        key = (check['region_id'], period)
        require(key not in seen, 'Duplicate monthly audit')
        seen.add(key)
        product = 'viirs-partial-2026' if period == 'partial-year' else 'viirs-monthly-2026'
        table = tables[product]
        select = table.region_id.eq(check['region_id'])
        if period != 'partial-year':
            select &= table.month.eq(period)
        rows = table.loc[select]
        require(len(rows) == 1, 'Monthly audit key does not identify one output row')
        compare_metrics(rows.iloc[0], check)
    require(len(seen) == 22, 'Monthly audit records missing')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['local-panel-dir', 'build-dir', 'geometry-check-script', 'raster-verification', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'Use a new output directory; existing releases are never overwritten')
    local = args.local_panel_dir.resolve()
    pin(local / 'verification.json', LOCAL_CHECK)
    pin(local / 'geometry-verification.json', GEOMETRY_CHECK)
    pin(args.raster_verification, RASTER_CHECK)
    pin(args.geometry_check_script, GEOMETRY_METHOD)
    for name, expected in METHOD_PINS.items():
        pin(ROOT / 'scripts' / name, expected)
    geom_name = EDITION + '.parquet'
    prepared_path = args.build_dir / 'geometry' / geom_name
    pin(prepared_path, PREPARED)
    pin(args.build_dir / 'monthly-geometry' / geom_name, PREPARED)
    pin(local / geom_name, EXPORTED)
    prepared = gpd.read_parquet(prepared_path)
    exported = gpd.read_parquet(local / geom_name)
    require(prepared.region_id.tolist() == exported.region_id.tolist(), 'Geometry identity mismatch')
    require(all(a.wkb == b.wkb for a, b in zip(prepared.geometry, exported.geometry)),
            'Exported geometry differs from audited input')
    review = read_json(local / 'geometry-verification.json')
    require(review['checks_passed'] is True and review['prepared_geometry_sha256'] == PREPARED,
            'Geometry review mismatch')
    require(review['code_sha256'] == GEOMETRY_METHOD, 'Geometry method mismatch')
    audit = read_json(args.raster_verification)
    tables = {product: read_pair(local, product) for product in PINS}
    check_fresh_audit(audit, tables)
    remote = subprocess.check_output(['git', '-C', str(ROOT), 'remote', 'get-url', 'origin'], text=True).strip()
    match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?', remote)
    require(match is not None, 'Expected a GitHub origin URL')
    repository_url = 'https://github.com/' + match.group(1)
    release_url = repository_url + '/releases/download/' + TAG
    downloads = []
    # All checks complete before creating a public output directory.
    args.output.mkdir(parents=True)
    for product, table in tables.items():
        for suffix, expected in zip(['csv', 'parquet'], PINS[product][1:]):
            name = f'nightlights_{EDITION}_{product}.{suffix}'
            target = args.output / name
            shutil.copyfile(local / name, target)
            pin(target, expected)
            record = {'geography': 'pc', 'boundary_edition': EDITION, 'product': product,
                      'file': name, 'bytes': target.stat().st_size, 'sha256': expected,
                      'rows': len(table), 'years': [int(table.year.min()), int(table.year.max())],
                      'url': release_url + '/' + name}
            if '2026' in product:
                require(table.partial_year.eq(True).all(), 'Partial-year flag missing')
                record.update(partial_year=True, period_start='2026-01-01', period_end='2026-10-31')
            downloads.append(record)
        # Verify the copied Parquet and CSV pair, including every column.
        read_pair(args.output, product)
    write_json(args.output / 'downloads.json', downloads)
    provenance = {
        'edition_id': EDITION, 'release_tag': TAG, 'scope': 'Numerical nightlights panels only',
        'identity_reference': 2004, 'state_code': 'S28', 'seats': [{'pc_no': 3, 'pc_name': 'Almora'}, {'pc_no': 4, 'pc_name': 'Nainital'}],
        'fixed_boundary_series': True, 'geometry_distributed': False,
        'boundary_download_available': False, 'boundary_source_terms_resolved': False,
        'boundary_method': 'Six Census 2011 district shells split by a registered interpretation of the 1981 Khatima edge; whole Bastiya retained. Approximate research geography.',
        'prepared_geometry_sha256': PREPARED, 'exported_geometry_sha256': EXPORTED,
        'prepared_and_exported_geometry_wkb_identical': True,
        'export_metadata_change': 'Review status updated after checks; geometry and numerical values unchanged.',
        'geometry_wkb_sha256': {row.region_id: hashlib.sha256(row.geometry.wkb).hexdigest() for row in prepared.itertuples()},
        'source_geometry': {'SHRUG': 'https://docs.devdatalab.org/SHRUG-Construction-Details/shrug-open-source-polygons/',
                            'historical_map_archive': 'https://census.devdatalab.org/district-handbooks-archive/1981/?state=uttar-pradesh'},
        'source_map_note': 'The archive supplies a map, not this prepared GIS geometry. Exact reconstruction requires locally acquired trace inputs; these are not distributed here.',
        'source_terms': {'SHRUG': 'CC BY-NC-SA 4.0', 'EOG': 'CC BY 4.0', 'Li': 'CC BY 4.0', 'Chen_V2': 'CC0 1.0',
                         'Census_trace': 'Redistribution basis unresolved; trace and maps excluded. No new licence is granted.'},
        'method_code_sha256': METHOD_PINS | {'verify-research-panel-inputs.py': GEOMETRY_METHOD},
        'packaging_script_sha256': digest(__file__),
        'annual_source_manifest_sha256': audit['manifest_sha256'],
        'monthly_source_sha256': audit['monthly_sources_sha256'],
        'limitations': ['Not certified, surveyed or annually changing electoral boundaries.',
                        'Registration held-out RMSE 1.269 km and maximum 2.935 km measure point localization, not boundary accuracy.',
                        'Original DMSP satellite-year composites are separate; native and harmonized scales are not interchangeable.',
                        'Native VIIRS 2012 covers April through December. VIIRS 2026 covers January through October and is partial-year.',
                        'Harmonized DMSP-like data end in 2024; VIIRS-like data end in 2025. Missing 2025 DMSP-like values are intentional.'],
    }
    write_json(args.output / 'provenance.json', provenance)
    verification = {
        'status': 'passed_for_panel_only_packaging', 'checked_on': '2026-11-29',
        'edition_id': EDITION, 'geometry_distributed': False, 'rasters_recomputed': False,
        'prepared_geometry_sha256': PREPARED, 'exported_geometry_sha256': EXPORTED,
        'geometry_wkb_unchanged': True, 'geometry_review_sha256': GEOMETRY_CHECK,
        'earlier_verification_sha256': LOCAL_CHECK, 'fresh_independent_raster_verification_sha256': RASTER_CHECK,
        'independent_method': audit['method'], 'annual_source_count': 115,
        'independent_annual_polygon_checks': 230, 'independent_monthly_partial_checks': 22,
        'all_252_audit_records_matched_to_exported_statistics': True,
        'source_files_checked': 10, 'copied_files_checked': 10,
        'csv_parquet_pairs_checked_before_and_after_copy': 5,
        'all_columns_roundtrip_passed': True, 'public_geometry_columns_or_metadata': False,
        'package_script_sha256': digest(__file__),
        'scope': review['scope'], 'source_terms_clearance_inferred_from_checks': False,
        'files': [{'file': r['file'], 'sha256': r['sha256'], 'rows': r['rows']} for r in downloads],
    }
    write_json(args.output / 'verification.json', verification)
    readme = '''# Almora and Nainital nightlights

Five numerical products for two fixed research footprints with 2004 parliamentary identities. Boundary geometry is not included.

| Product | Coverage | Files |
| --- | --- | --- |
| Original DMSP | 1992-2013; satellite-year composites retained | CSV, Parquet |
| Original VIIRS | 2012-2025; 2012 is April-December | CSV, Parquet |
| Harmonized | DMSP-like 1992-2024; VIIRS-like 1992-2025 | CSV, Parquet |
| VIIRS monthly | January-October 2026 | CSV, Parquet |
| VIIRS partial-year | January-October 2026 composite | CSV, Parquet |

Use `region_id` with year and, for original DMSP, satellite. Do not treat different satellites or sensor scales as interchangeable. Empty 2025 DMSP-like cells are intentional. The 2026 composite is partial-year and uses the recorded observation weighting; it is not an annual total.

The same approximate geography is used for every year: six 2011 district shells, an interpreted 1981 historical split and documented whole Bastiya. Registration has kilometre-scale uncertainty. These are research estimates, not certified boundaries or measurements on each year's actual electoral map.

All ten data files are unchanged from the checked local build. An independent audit recomputed 230 annual and 22 monthly/partial polygon results. Packaging matches all 252 audit records to these tables and verifies every CSV/Parquet column and checksum. Numerical agreement does not establish boundary accuracy.

The historical split's redistribution terms remain unresolved, so this release supplies statistics, methods and hashes without maps, geometry or trace coordinates. The upstream handbook supplies a reference map, not an identical GIS download. See `SOURCES.md` and `provenance.json`.

`downloads.json` lists the five products in both formats. `verification.json` records the compact audit. `SHA256SUMS.txt` checks every other file in this release.

The repository script `scripts/package-eastern-research-panels.py` reproduces this packaging from the pinned local build and checks. It does not calculate rasters, reconstruct the private trace or upload files.
'''
    (args.output / 'README.md').write_text(readme, encoding='utf-8')
    sources = '''# Sources and reuse terms

- Development Data Lab, [SHRUG geographic data](https://docs.devdatalab.org/SHRUG-Construction-Details/shrug-open-source-polygons/): [CC BY-NC-SA 4.0](https://docs.devdatalab.org/Getting-Started/license/). Preserve attribution, noncommercial and share-alike conditions for these outputs. The repository's general licence does not replace source-specific terms.
- [EOG DMSP](https://eogdata.mines.edu/products/dmsp/) and [VIIRS](https://eogdata.mines.edu/products/vnl/): CC BY 4.0. These products were made using nighttime-light data produced by the Earth Observation Group, Payne Institute for Public Policy, Colorado School of Mines. Native VIIRS mirror: [Baobab Tech](https://data-geo.baobabtech.app/vnl).
- [Li et al. 2020](https://doi.org/10.1038/s41597-020-0510-y), [harmonized data version 10](https://doi.org/10.6084/m9.figshare.9828827.v10): CC BY 4.0. DMSP-like values combine calibrated DMSP and converted VIIRS; they are not native VIIRS radiance.
- [Chen et al. 2021](https://doi.org/10.5194/essd-13-889-2021), [Chen et al. 2026](https://doi.org/10.34133/remotesensing.0874), [Version 2 data](https://doi.org/10.7910/DVN/YGIVCD): CC0 1.0 as recorded for dataset version 10.1. Earlier DMSP years are modelled onto a VIIRS-like scale.
- [Census 1981 Nainital handbook archive](https://census.devdatalab.org/district-handbooks-archive/1981/?state=uttar-pradesh): historical split reference, Government of India copyright 1987. The current [Census copyright policy](https://censusindia.gov.in/census.website/en/node/286) requests reproduction permission. No explicit redistribution licence for our trace was established. Maps, trace coordinates and derived geometry are excluded; this is not a grant of permission for them.
- PMGSY habitation reference points: Ministry of Rural Development, Government Open Data License India, 2022. Used for registration checks; point coordinates are not included in this release.

Only aggregate nightlights statistics are distributed. Preserve the source citations and documented research limitations. This release grants no new rights over third-party source material and does not describe the combined product as unrestricted open data.
'''
    (args.output / 'SOURCES.md').write_text(sources, encoding='utf-8')
    files = sorted(args.output.iterdir())
    require(len(files) == 15 and all(p.is_file() for p in files), 'Unexpected package contents')
    require({p.suffix for p in files} <= {'.csv', '.parquet', '.json', '.md'}, 'Forbidden public asset type')
    for path in files:
        if path.suffix in {'.json', '.md', '.csv'}:
            text = path.read_text(encoding='utf-8')
            require('\u2014' not in text, 'Authored em dash in public output')
            require(not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/|/home/', text), 'Workstation path in public output')
    sums = ''.join(f'{digest(p)}  {p.name}\n' for p in files)
    (args.output / 'SHA256SUMS.txt').write_text(sums, encoding='utf-8')
    print(json.dumps({'files': 16, 'data_files': 10, 'checksums_sha256': digest(args.output / 'SHA256SUMS.txt'),
                      'script_sha256': digest(__file__), 'release_url': release_url}, indent=2))


if __name__ == '__main__':
    main()
