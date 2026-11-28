"""Reconstruct historical parliamentary editions across the 2000 state splits."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/electoral/results'
spec = importlib.util.spec_from_file_location('electoral_gis', ROOT/'scripts/build-electoral-gis.py')
gis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gis)


def assembly_keys(value):
    return [(code, int(number)) for code, number in (key.split(':') for key in value.split())]


def reconstruct(assembly, composition, provenance):
    if assembly.duplicated(['ST_CODE', 'AC_NO']).any():
        raise ValueError('Duplicate assembly key')
    if composition.duplicated(['boundary_edition', 'state', 'pc_no']).any():
        raise ValueError('Duplicate parliamentary key')
    expected_groups = {(edition, st) for edition, info in provenance['editions'].items() for st in info['states']}
    if set(zip(composition.boundary_edition, composition.state)) != expected_groups:
        raise ValueError('Unexpected edition/state coverage')
    lookup = assembly.to_crs(4326).set_index(['ST_CODE', 'AC_NO'])
    output = []
    for edition, info in provenance['editions'].items():
        consumed = []
        for st, count in info['states'].items():
            entries = composition[composition.boundary_edition.eq(edition) & composition.state.eq(st)]
            expected = list(range(5,85)) if edition == 'pc-pre2000' and st == 'uttarpradesh' else list(range(1,count+1))
            if sorted(entries.pc_no) != expected:
                raise ValueError(f'Incomplete parliamentary roster: {edition} {st}')
            for r in entries.to_dict('records'):
                keys = assembly_keys(r['source_assembly_keys'])
                if not keys or keys != sorted(set(keys)):
                    raise ValueError('Duplicate or unordered assembly membership')
                pieces = lookup.loc[keys]
                if '|'.join(pieces.AC_NAME.astype(str)) != r['source_assembly_names']:
                    raise ValueError('Assembly identity differs')
                if (r['first_election_year'], r['last_election_year']) != (info['first_year'], info['last_year']):
                    raise ValueError('Unexpected boundary period')
                repaired = pieces.geometry.map(gis.polygonal)
                if repaired.isna().any() or repaired.is_empty.any():
                    raise ValueError('Unusable assembly polygon')
                geometry = gis.polygonal(shapely.union_all(repaired.to_numpy()))
                if geometry is None or not geometry.is_valid:
                    raise ValueError('Invalid reconstructed geometry')
                output.append({**r, 'pc':r['pc_no'], 'assembly_count':len(keys),
                    'geometry_credit':'Sandip Sukhtankar and Manasa Patnam',
                    'geometry_terms':'Research use with attribution; share improvements',
                    'geometry':geometry})
                consumed.extend(keys)
        # Require an exact partition of the retained map. The three UP segments
        # belonged to the five unavailable hill PCs before the state split.
        expected_keys = {(code,n) for code,count in provenance['expected_source_counts'].items()
                         for n in range(1,count+1)}
        if edition == 'pc-pre2000':
            expected_keys -= {('S24',40), ('S24',399), ('S24',400)}
        if len(consumed) != len(set(consumed)) or set(consumed) != expected_keys:
            raise ValueError(f'Incomplete or duplicate assembly partition: {edition}')
    return gpd.GeoDataFrame(output, crs=4326)


def build(assembly_path, output):
    provenance_path = DATA/'historical-reorganisation-provenance.json'
    provenance = json.loads(provenance_path.read_text(encoding='utf-8'))
    for filename, expected in provenance['assembly_source']['files'].items():
        if gis.digest(assembly_path.parent/filename) != expected:
            raise ValueError(f'Assembly source hash differs: {filename}')
    for filename, expected in provenance['input_tables'].items():
        if gis.digest(DATA/filename) != expected:
            raise ValueError(f'Reviewed table hash differs: {filename}')
    assembly = gpd.read_file(assembly_path)
    composition = pd.read_csv(DATA/'historical-reorganisation-pc-composition.csv', keep_default_na=False)
    result = reconstruct(assembly, composition, provenance)
    output.mkdir(parents=True, exist_ok=True)
    files = []
    for edition, frame in result.groupby('boundary_edition'):
        for extension in ['parquet', 'geojson']:
            path = output/f'india-{edition}-reconstructed.{extension}'
            if extension == 'parquet':
                frame.to_parquet(path, compression='zstd')
            else:
                frame.to_file(path, driver='GeoJSON')
            files.append(path)
    audit = dict(features=len(result), invalid_output_geometries=int((~result.geometry.is_valid).sum()),
        unique_keys=len(result), crs='EPSG:4326',
        features_by_edition=result.groupby('boundary_edition').size().to_dict(),
        assembly_memberships_by_edition=result.groupby('boundary_edition').assembly_count.sum().to_dict(),
        provenance_sha256=gis.digest(provenance_path),
        files={p.name:dict(bytes=p.stat().st_size,sha256=gis.digest(p)) for p in files})
    (output/'historical-reorganisation-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in audit.items() if k!='files'},flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembly-file',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    build(args.assembly_file,args.output)
