"""Independently check the declared approximation against its source operands.

This does not import the builder or certify the historical territorial limits.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import union_all


def area(geometry):
    if geometry.is_empty:
        return 0.0
    return float(gpd.GeoSeries([geometry], crs=4326).to_crs(32644).area.iloc[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('inputs', 'geometry', 'build-report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    report = json.loads(a.build_report.read_text(encoding='utf8'))
    paths = {}
    for key, record in report['inputs'].items():
        p = a.inputs / record['file']
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record['sha256']
        paths[key] = p
    boundary = gpd.read_parquet(a.geometry).to_crs(4326).set_index('pc_no')
    assert set(boundary.index) == {1, 2} and boundary.state_code.eq('S28').all()
    assert boundary.is_valid.all() and not boundary.is_empty.any()
    assert boundary.approximated.all() and not boundary.exact_historical_extent_verified.any()
    one, two = boundary.loc[1].geometry, boundary.loc[2].geometry
    districts = gpd.read_parquet(paths['districts']).to_crs(4326).set_index('pc11_district_id')
    shell = union_all(districts.loc[['056', '057', '058', '059', '060', '061']].geometry)
    cross = pd.read_csv(paths['crosswalk'], dtype=str)
    villages = gpd.read_parquet(paths['villages']).to_crs(4326).set_index('pc11_tv_id')
    checks = []
    chosen = {}
    for prefix, target in [('03', one), ('02', two), ('05', two)]:
        codes = cross.loc[(cross.origin_prefix == prefix) & cross.code2011.notna(), 'code2011']
        chosen[prefix] = union_all(villages.loc[codes].geometry)
        for code in codes:
            source = villages.loc[code].geometry
            source_outside = area(source.difference(shell))
            error = area(source.intersection(shell).difference(target))
            assert error < .1, (prefix, code, error)
            checks.append({'code2011': code, 'origin_prefix': prefix,
                           'outside_assigned_pc_within_source_shell_m2': error,
                           'source_outside_six_district_shell_m2': source_outside})
    assert len(checks) == 671 and sum(c['origin_prefix'] == '03' for c in checks) == 168
    urban = gpd.read_parquet(paths['urban']).to_crs(4326)
    city = urban.loc[urban.pc11_tv_id.isin(['800309', '800310'])].geometry.union_all()
    bah = gpd.read_parquet(paths['bah_bazar']).to_crs(4326).geometry.union_all()
    original = gpd.read_parquet(paths['original_pc']).to_crs(4326)
    unresolved = districts.loc['058'].geometry.difference(union_all(list(chosen.values())))
    expected_forest = unresolved.intersection(original.loc[original.PC_NO == 1].geometry.iloc[0])
    checks_area = {
        'unassigned_source_shell_m2': area(shell.difference(one.union(two))),
        'outside_source_shell_m2': area(one.union(two).difference(shell)),
        'pc_overlap_m2': area(one.intersection(two)),
        'urban_source_outside_garhwal_m2': area(city.difference(two)),
        'bah_bazar_source_outside_tehri_m2': area(bah.difference(one)),
        'unresolved_forest_source_rule_difference_m2': area(expected_forest.symmetric_difference(one.intersection(unresolved))),
    }
    assert all(value < .1 for value in checks_area.values()), checks_area
    export = gpd.read_file(a.geometry.with_suffix('.geojson')).set_index('pc_no')
    assert export.is_valid.all()
    assert all(boundary.loc[i].geometry.equals_exact(export.loc[i].geometry, 1e-12) for i in (1, 2))
    result = {'checks_passed': True, 'accepted_scope': 'fixed_later_source_partition',
              'exact_historical_extent_verified': False,
              'independent_method': 'Check each source village, city and Bah Bazar operand and the remaining original forest-edge assignment separately, then verify shell conservation and exported coordinates. No builder import.',
              'numerical_area_tolerance_m2': .1, 'area_checks': checks_area,
              'source_village_area_outside_fixed_shell_m2': sum(c['source_outside_six_district_shell_m2'] for c in checks),
              'village_checks': checks, 'source_hashes_checked': len(paths),
              'geographic_limit': 'These checks validate the stated approximation. Earlier official-map reviews retain uncertainty in historical municipal, cantonment, forest and Bah Bazar extents.',
              'geometry_sha256': hashlib.sha256(a.geometry.read_bytes()).hexdigest(),
              'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf8')
    print(json.dumps({'checks_passed': True, 'village_checks': len(checks), **checks_area}))


if __name__ == '__main__':
    main()
