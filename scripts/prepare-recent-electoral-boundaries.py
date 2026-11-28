"""Prepare pinned Assam and West Bengal results-map geometry for GIS joins."""
import argparse
import importlib.util
import json
import shutil
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('electoral_gis', ROOT/'scripts/build-electoral-gis.py')
gis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gis)


def prepare(frame, expected):
    required = {'ST_CODE', 'ST_NAME', 'AC_NO', 'AC_NAME', 'geometry'}
    if not required.issubset(frame.columns):
        raise ValueError('Missing boundary identity fields')
    if frame.crs is None or frame.crs.to_epsg() != 4326:
        raise ValueError('Expected source coordinates in EPSG:4326')
    if not frame.ST_CODE.eq(expected['state_code']).all():
        raise ValueError('Unexpected state code')
    if not frame.ST_NAME.map(gis.state).eq(expected['state']).all():
        raise ValueError('Unexpected state name')
    numbers = pd.to_numeric(frame.AC_NO, errors='raise')
    if not numbers.eq(numbers.astype(int)).all():
        raise ValueError('Non-integer constituency number')
    if sorted(numbers.tolist()) != list(range(1, expected['features'] + 1)):
        raise ValueError('Incomplete or duplicate constituency roster')
    if frame.AC_NAME.isna().any() or frame.AC_NAME.str.strip().eq('').any():
        raise ValueError('Missing constituency name')
    if frame.geometry.isna().any() or frame.geometry.is_empty.any():
        raise ValueError('Missing geometry')
    if not frame.geom_type.isin(['Polygon', 'MultiPolygon']).all():
        raise ValueError('Expected polygon source geometry')
    result = frame.copy().sort_values('AC_NO').reset_index(drop=True)
    invalid = ~result.geometry.is_valid
    result['geometry_repaired'] = invalid
    result.geometry = result.geometry.map(gis.polygonal)
    if result.geometry.isna().any() or result.geometry.is_empty.any() or not result.geometry.is_valid.all():
        raise ValueError('Unusable repaired polygon')
    bounds = result.bounds
    if not (bounds.minx.gt(85) & bounds.maxx.lt(97) & bounds.miny.gt(20) & bounds.maxy.lt(30)).all():
        raise ValueError('Coordinates outside the expected region')
    result['state'] = expected['state']
    result['boundary_edition'] = expected['build_id']
    result['source_url'] = expected['mirror_url']
    result['source_credit'] = 'Election Commission of India; GeoJSON conversion by saisantoshv3'
    result['source_terms'] = 'No data licence specified by the mirror; original source terms apply'
    variants = expected.get('name_variants', {})
    for number, review in variants.items():
        actual = result.loc[result.AC_NO.eq(int(number)), 'AC_NAME'].iloc[0]
        if actual != review['source_name']:
            raise ValueError(f'Reviewed source name changed: {number}')
    result['name_variants'] = result.AC_NO.map(lambda n: '|'.join(variants.get(str(int(n)), {}).get('result_names', [])))
    repairs = result.loc[invalid, ['AC_NO', 'AC_NAME']].to_dict('records')
    return result, repairs


def build(source_dir, output, provenance_path):
    provenance = json.loads(provenance_path.read_text(encoding='utf-8'))
    output.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, entry in provenance['editions'].items():
        source = source_dir/entry['source_filename']
        if gis.digest(source) != entry['source_sha256']:
            raise ValueError(f'Source bytes differ: {source.name}')
        result, repairs = prepare(gpd.read_file(source), entry)
        shutil.copyfile(source, output/source.name)
        parquet = output/(entry['output_stem']+'.parquet')
        geojson = output/(entry['output_stem']+'.geojson')
        result.to_parquet(parquet, compression='zstd')
        result.to_file(geojson, driver='GeoJSON')
        for check in [gpd.read_parquet(parquet), gpd.read_file(geojson)]:
            assert len(check) == entry['features'] and check.geometry.is_valid.all()
            assert not check.geometry.is_empty.any() and check.crs.to_epsg() == 4326
        reports[name] = dict(features=len(result), unique_keys=len(result), crs='EPSG:4326',
            invalid_input_geometries=len(repairs), invalid_output_geometries=0,
            repaired_constituencies=repairs, source_sha256=entry['source_sha256'],
            files={p.name:dict(bytes=p.stat().st_size, sha256=gis.digest(p))
                   for p in [parquet, geojson, output/source.name]})
    report = dict(checked_on=provenance['checked_on'], editions=reports,
                  provenance_sha256=gis.digest(provenance_path))
    (output/'recent-ac-audit.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:{x:v[x] for x in ['features','invalid_input_geometries','invalid_output_geometries']} for k,v in reports.items()}), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--provenance', type=Path, default=ROOT/'data/electoral/results/recent-ac-provenance.json')
    args = parser.parse_args()
    build(args.source_dir, args.output, args.provenance)
