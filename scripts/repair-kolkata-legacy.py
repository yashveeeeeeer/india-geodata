#!/usr/bin/env python3
"""Repair only the invalid legacy Ward 36; retain the 141-ward edition."""
import hashlib
import json
from pathlib import Path

from pyproj import Transformer
from shapely import make_valid
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'data/urban/municipal-boundaries/kolkata'


def repair():
    path = FOLDER / 'kolkata.geojson'
    # Git publishes LF bytes even when a Windows checkout uses CRLF.
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    doc = json.loads(raw)
    assert sorted(int(f['properties']['WARD']) for f in doc['features']) == list(range(1, 142))
    ward = next(f for f in doc['features'] if f['properties']['WARD'] == '36')
    geometry = shape(ward['geometry'])
    if geometry.is_valid:
        print('Ward 36 is already valid; no change')
        return
    fixed = make_valid(geometry)
    assert fixed.is_valid and fixed.geom_type in ('Polygon', 'MultiPolygon')
    project = Transformer.from_crs(4326, 6933, always_xy=True).transform
    before, after = transform(project, geometry).area, transform(project, fixed).area
    assert abs(before - after) < 0.01
    ward['geometry'] = mapping(fixed)
    # The source has one feature per line. Keep untouched features' original
    # bytes and replace only the repaired feature and collection display name.
    lines = raw.decode('utf-8').splitlines(keepends=True)
    replaced = False
    for index, line in enumerate(lines):
        body = line.strip().rstrip(',')
        if body.startswith('{ "type": "Feature"'):
            feature = json.loads(body)
            if feature['properties']['WARD'] == '36':
                lines[index] = json.dumps(ward, ensure_ascii=False) + (',' if line.strip().endswith(',') else '') + '\n'
                replaced = True
        elif line.strip() == '"name": "kolkata",':
            lines[index] = '"name": "Legacy wards 1–141",\n'
    assert replaced
    path.write_text(''.join(lines), encoding='utf-8', newline='')
    result = json.loads(path.read_text(encoding='utf-8'))
    assert all(shape(f['geometry']).is_valid for f in result['features'])
    audit = {'reviewed_on': '2026-12-12', 'ward': '36', 'feature_count': 141,
             'original_sha256': hashlib.sha256(raw).hexdigest(),
             'repaired_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
             'issue': explain_validity(geometry), 'method': 'GEOS make_valid',
             'equal_area_crs': 'EPSG:6933', 'area_before_m2': before, 'area_after_m2': after,
             'area_difference_m2': after - before, 'other_ward_geometries_changed': False,
             'edition': 'Legacy wards 1–141; source reference date unverified'}
    (FOLDER / 'repair-audit.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='utf-8')
    print(audit)


if __name__ == '__main__':
    repair()
