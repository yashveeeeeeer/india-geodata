#!/usr/bin/env python3
"""Rebuild reviewed Baramulla/Ladakh research footprints from existing polygons.

Use the original PMGSY archives, DataMeet unsimplified PC shapefile and the
release's source-blocks.csv. This preserves source dates and historical limits;
it does not recover exact 2004 territorial extent or create a seamless partition.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely
from shapely.geometry import Polygon

SOURCE_HASHES = {
    'jk': 'bea8f01ef78af90a926cea8c31e9a7f56068643704ed58ad2089f3346b932197',
    'ladakh': 'ddc0e67058f9e6febd35e7835bee7a0e80049e993cdca46c23e1cdb34edc03a8',
    'datameet': 'b957908218b43eccf31bf6166bf2d01ed3a4576d6b218787334cb1756659ab51',
}
GEOMETRY_HASHES = {
    'baramulla': '7da78f1169b40205cda955b8a829f8a143a25f44f0a352d229c9b33ed4f75763',
    'ladakh': 'c3684ffd90a70c3b26520a8be760e0ad57ec5f49f431ed3665497af2190910c4',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def wsha(geometry):
    return hashlib.sha256(shapely.to_wkb(geometry, byte_order=1)).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['jk', 'ladakh', 'datameet', 'blocks', 'output']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    for name, expected in SOURCE_HASHES.items():
        if sha(getattr(a, name)) != expected:
            raise ValueError(f'Original source changed: {name}')
    selected = pd.read_csv(a.blocks)
    base = gpd.read_file(a.datameet)
    assert base.crs.to_epsg() == 4326
    base = base[(base.ST_CODE == '01') & (base.PC_CODE == 1)]
    assert len(base) == 1
    rows = []
    for key, path, pcno, count in [('baramulla', a.jk, 1, 62), ('ladakh', a.ladakh, 4, 31)]:
        raw = gpd.read_file('zip://'+str(path.resolve()))
        assert raw.crs.to_epsg() == 4326
        expected = selected[selected.candidate.eq(key)].set_index('block_id')
        frame = raw[raw.BLOCK_ID.isin(expected.index)].copy()
        assert len(frame) == len(expected) == count and frame.BLOCK_ID.is_unique
        for row in frame.itertuples():
            assert wsha(row.geometry) == expected.loc[row.BLOCK_ID, 'raw_wkb_sha256']
        if key == 'baramulla':
            assert frame.is_valid.all()
            original = frame.geometry.union_all()
            holes = [Polygon(ring) for part in shapely.get_parts(original) for ring in part.interiors]
            fill = shapely.union_all(holes).intersection(base.geometry.iloc[0])
            geometry = original.union(fill)
            assert geometry.exterior.equals(original.exterior)
        else:
            assert (~frame.is_valid).sum() == 2
            geometry = frame.geometry.make_valid().union_all()
        assert geometry.is_valid and wsha(geometry) == GEOMETRY_HASHES[key]
        rows.append({'state_code': 'S09', 'pc_no': pcno, 'pc_name': key.title(),
            'state': 'Jammu and Kashmir', 'identity_reference_year': 2004,
            'historical_framework': 'Retained 1976 parliamentary schedule; district extent as at 1 August 1975',
            'fixed_boundary_series': True, 'geometry_repaired': True,
            'exact_historical_extent_verified': False, 'exact_administered_boundary_verified': False,
            'geometry_scope': 'Fixed source-footprint research candidate; not a seamless historical PC partition',
            'source_file_revision_year': 2022,
            'geometry_observation_date': 'Unknown; source revision date is not survey date',
            'geometry': geometry})
    result = gpd.GeoDataFrame(rows, crs=4326)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(a.output, index=False)
    print(json.dumps({'regions': len(result), 'geometry_hashes': GEOMETRY_HASHES,
        'file_sha256': sha(a.output), 'exact_historical_extent_verified': False}))


if __name__ == '__main__':
    main()
