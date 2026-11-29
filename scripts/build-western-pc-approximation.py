"""Build an explicitly approximate Tehri Garhwal/Garhwal source partition.

Reuse fixed Census 2011 polygons and the original PC forest edge. This is not
a recovery of the exact historical municipal, cantonment or forest perimeter.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import make_valid, union_all


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('districts', 'original-pc', 'villages', 'crosswalk', 'urban', 'bah-bazar', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), 'Use a new output directory.'
    inputs = {name: getattr(args, name) for name in
              ('districts', 'original_pc', 'villages', 'crosswalk', 'urban', 'bah_bazar')}
    pins = {name: {'file': path.name, 'sha256': sha(path)} for name, path in inputs.items()}
    # Overlay in the common source CRS to retain shared source vertices. Use
    # projected copies only for area diagnostics, never to fit the boundary.
    districts = gpd.read_parquet(args.districts).to_crs(4326).set_index('pc11_district_id')
    shell = union_all(districts.loc[['056', '057', '058', '059', '060', '061']].geometry)
    west = union_all(districts.loc[['056', '059', '060']].geometry)
    rudra = districts.loc['058'].geometry
    original = gpd.read_parquet(args.original_pc).to_crs(4326)
    old_edge = original.loc[original.PC_NO == 1].geometry.iloc[0].intersection(rudra)
    villages = gpd.read_parquet(args.villages).to_crs(4326)
    cross = pd.read_csv(args.crosswalk, dtype=str)
    selected = villages[villages.pc11_tv_id.isin(cross.loc[cross.origin_prefix == '03', 'code2011'])]
    foreign = villages[villages.pc11_tv_id.isin(cross.loc[cross.origin_prefix.isin(['02', '05']), 'code2011'])]
    assert len(selected) == 168 and len(foreign) == 503
    # Unknown forest territory retains the old source edge. Do not assign it
    # from a modern block name, map colour, area-matched buffer or invented line.
    transfer = old_edge.difference(foreign.geometry.union_all()).union(selected.geometry.union_all())
    urban = gpd.read_parquet(args.urban).to_crs(4326)
    city = urban[urban.pc11_tv_id.isin(['800309', '800310'])].geometry.union_all()
    assert len(urban[urban.pc11_tv_id.isin(['800309', '800310'])]) == 2
    bah = gpd.read_parquet(args.bah_bazar).to_crs(4326).geometry.union_all()
    # Apply documented village membership to the whole union as well: rounded
    # district edges can extend fractionally across a neighbouring village.
    pc1 = union_all([west, transfer, bah]).difference(foreign.geometry.union_all()).difference(city).intersection(shell)
    pc2 = shell.difference(pc1)
    assert pc1.is_valid and pc2.is_valid
    frame = gpd.GeoDataFrame({
        'state_code': ['S28', 'S28'], 'pc_no': [1, 2],
        'pc_name': ['Tehri Garhwal', 'Garhwal'],
        'approximated': [True, True], 'exact_historical_extent_verified': [False, False],
        'reference_election_year': [2004, 2004],
        'urban_reference': ['Census 2011 source footprints'] * 2,
        'forest_reference': ['Original PC edge with documented village corrections'] * 2,
        'coverage': ['Complete partition of six source district polygons'] * 2,
        'historical_limits': ['Later urban limits; uncertain forest and Bah Bazar extent'] * 2,
    }, geometry=[pc1, pc2], crs=4326)
    cleanup = []
    for i, geometry in enumerate(frame.geometry):
        fixed = make_valid(geometry)
        if fixed.geom_type == 'GeometryCollection':
            fixed = union_all([g for g in fixed.geoms if g.geom_type in ('Polygon', 'MultiPolygon')])
        delta = abs(gpd.GeoSeries([fixed], crs=4326).to_crs(32644).area.iloc[0] -
                    gpd.GeoSeries([geometry], crs=4326).to_crs(32644).area.iloc[0])
        assert delta < .001 and fixed.is_valid, (i, delta, geometry.geom_type, fixed.geom_type, fixed.is_valid)
        cleanup.append(float(delta))
        frame.loc[i, 'geometry'] = fixed
    args.output.mkdir(parents=True)
    target = args.output / 'western-pc-approximated.parquet'
    frame.to_parquet(target, index=False)
    frame.to_file(args.output / 'western-pc-approximated.geojson', driver='GeoJSON')
    report = {'inputs': pins, 'builder_sha256': sha(Path(__file__)),
              'output_sha256': sha(target), 'selected_villages': len(selected),
              'foreign_villages': len(foreign), 'approximation_scope': 'fixed_later_source_partition',
              'exact_historical_extent_verified': False,
              'source_shell_area_km2': gpd.GeoSeries([shell], crs=4326).to_crs(32644).area.iloc[0] / 1e6,
              'urban_reference_area_km2': gpd.GeoSeries([city], crs=4326).to_crs(32644).area.iloc[0] / 1e6,
              'pc_area_km2': frame.to_crs(32644).area.div(1e6).tolist(),
              'numerical_cleanup_area_delta_m2': cleanup}
    (args.output / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
