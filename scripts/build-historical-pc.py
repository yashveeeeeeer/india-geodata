"""Reconstruct selected historical PC polygons from verified ECI AC membership."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('electoral_gis', ROOT/'scripts/build-electoral-gis.py')
gis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gis)


def reconstruct(assembly, composition, states):
    """Require a complete, non-overlapping membership list within each reviewed state."""
    if assembly.duplicated(['ST_CODE', 'AC_NO']).any():
        raise ValueError('Duplicate source assembly key')
    if composition.duplicated(['state_code', 'pc_no']).any():
        raise ValueError('Duplicate parliamentary key')
    if set(composition.state_code) != set(states):
        raise ValueError('Composition state coverage differs from provenance')
    assembly = assembly.to_crs(4326)
    lookup = assembly.set_index(['ST_CODE', 'AC_NO'])
    output, membership = [], []
    for code, expected in states.items():
        entries = composition[composition.state_code.eq(code)].sort_values('pc_no')
        if entries.pc_no.tolist() != list(range(1, expected['parliamentary_count'] + 1)):
            raise ValueError(f'Incomplete parliamentary roster: {code}')
        consumed = []
        for r in entries.to_dict('records'):
            numbers = [int(n) for n in r['assembly_numbers'].split()]
            if not numbers or numbers != sorted(set(numbers)):
                raise ValueError(f'Duplicate or unordered assembly membership: {code} {r["pc_no"]}')
            if r['state'] != expected['state']:
                raise ValueError(f'Unexpected state identity: {code}')
            pieces = lookup.loc[[(code, n) for n in numbers]]
            if '|'.join(pieces.AC_NAME.astype(str)) != r['assembly_names']:
                raise ValueError(f'Assembly identity differs: {code} {r["pc_no"]}')
            repaired = pieces.geometry.map(gis.polygonal)
            if repaired.isna().any() or repaired.is_empty.any():
                raise ValueError(f'Unusable assembly polygon: {code} {r["pc_no"]}')
            geometry = gis.polygonal(shapely.union_all(repaired.to_numpy()))
            if geometry is None or not geometry.is_valid:
                raise ValueError(f'Invalid derived polygon: {code} {r["pc_no"]}')
            output.append(dict(state_code=code, state=r['state'], pc=r['pc_no'],
                pc_name=r['pc_name'], assembly_numbers=r['assembly_numbers'],
                name_variants=r.get('result_name_variants', ''),
                assembly_count=len(numbers), composition_pdf_page=int(r['pdf_page']),
                boundary_edition='pc-pre2008', first_election_year=1977, last_election_year=2008,
                geometry_credit='Sandip Sukhtankar and Manasa Patnam',
                geometry_terms='Research use with attribution; share improvements',
                geometry_source='https://uva.theopenscholar.com/sandip-sukhtankar/data',
                composition_source='https://www.eci.gov.in/146-archive-delimitation-orders',
                geometry=geometry))
            for n, (_, ac) in zip(numbers, pieces.iterrows()):
                membership.append(dict(state_code=code, ac_no=n, ac_name=ac.AC_NAME,
                    verified_pc_no=r['pc_no'], verified_pc_name=r['pc_name'],
                    source_pc_no=ac.PC_NO_1, source_pc_name=ac.PC_NAME,
                    parent_number_disagrees=bool(pd.isna(ac.PC_NO_1) or int(ac.PC_NO_1) != r['pc_no'])))
            consumed.extend(numbers)
        actual = assembly[assembly.ST_CODE.eq(code)].AC_NO.astype(int).tolist()
        if sorted(consumed) != sorted(actual) or len(actual) != expected['assembly_count']:
            raise ValueError(f'Incomplete or duplicated assembly partition: {code}')
    result = gpd.GeoDataFrame(output, crs=4326)
    return result, pd.DataFrame(membership)


def build(assembly_path, composition_path, provenance_path, output):
    provenance = json.loads(provenance_path.read_text(encoding='utf-8'))
    for name, expected in provenance['assembly_source']['files'].items():
        path = assembly_path.parent/name
        if gis.digest(path) != expected:
            raise ValueError(f'Assembly source hash differs: {name}')
    assembly = gpd.read_file(assembly_path)
    composition = pd.read_csv(composition_path, keep_default_na=False)
    result, membership = reconstruct(assembly, composition, provenance['states'])
    output.mkdir(parents=True, exist_ok=True)
    stem = 'india-pc-pre2008-reconstructed'
    result.to_parquet(output/f'{stem}.parquet', compression='zstd')
    result.to_file(output/f'{stem}.geojson', driver='GeoJSON')
    membership.to_csv(output/'historical-pc-membership.csv', index=False)
    selected = assembly[assembly.ST_CODE.isin(provenance['states'])]
    audit = dict(features=len(result), states=len(provenance['states']),
        assembly_features=len(membership), unique_keys=len(result), crs='EPSG:4326',
        invalid_input_geometries=int((~selected.geometry.is_valid).sum()),
        invalid_output_geometries=int((~result.geometry.is_valid).sum()),
        source_parent_number_disagreements=int(membership.parent_number_disagrees.sum()),
        composition_sha256=gis.digest(composition_path), provenance=provenance,
        files={p.name:dict(bytes=p.stat().st_size, sha256=gis.digest(p))
            for p in sorted(output.glob(f'{stem}.*'))})
    (output/'historical-pc-audit.json').write_text(json.dumps(audit, indent=2)+'\n', encoding='utf-8')
    print({k: v for k, v in audit.items() if k not in {'provenance', 'files'}}, flush=True)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembly-file', type=Path, required=True)
    parser.add_argument('--composition', type=Path, default=ROOT/'data/electoral/results/historical-pc-composition.csv')
    parser.add_argument('--provenance', type=Path, default=ROOT/'data/electoral/results/historical-pc-provenance.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    build(args.assembly_file, args.composition, args.provenance, args.output)


if __name__ == '__main__':
    main()
