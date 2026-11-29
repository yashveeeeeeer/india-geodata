"""Independently inspect exported state GIS against inputs and SOI reference.

The pass gate is for an approximate state-framework product, not exact-day
survey accuracy. This verifier does not import the builder.
"""
import argparse
import csv
import hashlib
import json
import unicodedata
from itertools import combinations
from pathlib import Path

import geopandas as gpd
from shapely import make_valid, union_all
from shapely.geometry import MultiPolygon, Point


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.upper())
                   if not unicodedata.combining(c))


def same_geometry(a, b):
    if a.geom_type == 'Polygon':
        a = MultiPolygon([a])
    if b.geom_type == 'Polygon':
        b = MultiPolygon([b])
    return a.equals_exact(b, tolerance=0, normalize=True)


def comparison_repairs(frame):
    """Repair temporary projected copies, recording any numerical area change."""
    log = []
    for index in frame.index[~frame.is_valid]:
        before = frame.loc[index].geometry
        after = make_valid(before)
        delta = abs(after.area - before.area) / 1e6
        assert delta < .001, ('nontrivial comparison repair', index, delta)
        frame.at[index, 'geometry'] = after
        log.append({'index': str(index), 'absolute_area_change_km2': delta})
    return log


def main(a):
    output = a.output
    stem = 'india-states-2001-approximated'
    frames = {
        'parquet': gpd.read_parquet(output / (stem + '.parquet')),
        'geojson': gpd.read_file(output / (stem + '.geojson')),
        'gpkg': gpd.read_file(output / (stem + '.gpkg'), layer='states_2001'),
    }
    parts = gpd.read_file(a.districts).to_crs(4326)
    island = gpd.read_parquet(a.islands).to_crs(4326).set_index('state_code')
    official = gpd.read_parquet(a.soi).to_crs(6933)
    official['key'] = official.STATE.map(normalize)
    reference_repairs = comparison_repairs(official)
    data = frames['parquet'].set_index('state_code')
    expected_codes = {f'{i:02}' for i in range(1, 36)}
    assert set(data.index) == expected_codes and len(data) == 35
    assert data.state_name.nunique() == 35
    assert data.unit_type.value_counts().to_dict() == {'state': 28, 'union_territory': 7}
    assert data.loc['05', 'state_name'] == 'Uttaranchal'
    assert data.loc['34', 'state_name'] == 'Pondicherry'
    assert data.valid_from.isna().all() and data.valid_to.isna().all()
    assert data.precision.eq('approximated').all()
    format_checks = []
    for format_name, frame in frames.items():
        frame = frame.set_index('state_code').to_crs(4326)
        assert frame.is_valid.all() and not frame.is_empty.any()
        assert set(frame.index) == expected_codes and len(frame) == 35
        for code, row in frame.iterrows():
            assert same_geometry(row.geometry, data.loc[code].geometry)
            for field in ['state_name', 'framework_year', 'unit_type', 'precision', 'source', 'license', 'limitations']:
                assert row[field] == data.loc[code, field]
        format_checks.append({'format': format_name, 'features': len(frame), 'valid': True,
                              'geometry_and_attributes_match': True})
    print('All three exported formats match exactly', flush=True)
    source_checks = []
    for code, row in data.iterrows():
        if code in ['31', '35']:
            expected = island.loc[{'31': 'U06', '35': 'U01'}[code]].geometry
        else:
            selected = parts[parts.ST_CEN_CD.isin([code, '99'] if code == '01' else [code])]
            expected = union_all(selected.geometry)
        assert same_geometry(row.geometry, expected), code
        source_checks.append({'state_code': code, 'equals_expected_source_union': True})
    print('All 35 features match their expected source geometry', flush=True)
    equal_area = data.to_crs(6933)
    projected_output_repairs = comparison_repairs(equal_area)
    comparison = []
    maps = {'01': ['JAMMU AND KASHMIR', 'LADAKH'], '05': ['UTTARAKHAND'],
            '21': ['ODISHA'], '28': ['ANDHRA PRADESH', 'TELANGANA'],
            '34': ['PUDUCHERRY'], '35': ['ANDAMAN & NICOBAR']}
    for code, row in equal_area.iterrows():
        if code in ['25', '26']:
            continue
        keys = maps.get(code, [normalize(row.state_name)])
        selected = official[official.key.isin(keys)]
        assert len(selected) == len(keys), (code, keys)
        ref = union_all(selected.geometry)
        geom = row.geometry
        iou = geom.intersection(ref).area / geom.union(ref).area
        # Small island footprints have independently reviewed omission limits.
        # They are not passed off as exact or complete through a mainland gate.
        if code not in ['31', '35']:
            assert iou >= .85, (code, iou)
        comparison.append({'state_code': code, 'state_name': row.state_name,
                           'iou_with_current_soi': round(iou, 6),
                           'output_area_km2': round(geom.area / 1e6, 6),
                           'reference_area_km2': round(ref.area / 1e6, 6)})
    merged = union_all(equal_area.loc[['25', '26']].geometry)
    ref = union_all(official[official.key == 'DADRA & NAGAR HAVELI & DAMAN & DIU'].geometry)
    ratio = merged.intersection(ref).area / merged.union(ref).area
    assert ratio > .85
    comparison.append({'state_code': '25+26', 'iou_with_current_soi': round(ratio, 6),
                       'note': 'Compared jointly because the current reference merges the two former UTs'})
    print('Independent SOI placement comparisons complete', flush=True)
    overlaps = []
    for (code1, r1), (code2, r2) in combinations(equal_area.iterrows(), 2):
        area = r1.geometry.intersection(r2.geometry).area / 1e6
        if area > .000001:
            overlaps.append({'a': code1, 'b': code2, 'area_km2': round(area, 6)})
    # An atlas-scale dissolve can preserve tiny upstream slivers, not large
    # competing state interiors. Never trim them to conceal the discrepancy.
    assert max((x['area_km2'] for x in overlaps), default=0) < 1
    controls = [('IMD New Delhi', 77.2, 28 + 35/60, '07')]
    control_file = Path(__file__).resolve().parents[1] / 'data/census/historical/corrected-2001/island-controls.csv'
    with control_file.open(encoding='utf-8') as stream:
        official_points = list(csv.DictReader(stream))
    assert len(official_points) == 13
    controls.extend((r['name'], float(r['lon']), float(r['lat']), '31') for r in official_points)
    probe_results = []
    for place, lon, lat, code in controls:
        matched = data.index[data.intersects(Point(lon, lat))].tolist()
        assert matched == [code], (place, matched)
        probe_results.append({'place': place, 'lon': lon, 'lat': lat, 'expected_state': code,
                              'matched_states': matched})
    old = gpd.read_parquet(a.historical).to_crs(6933)
    delhi_ref = union_all(official[official.key == 'DELHI'].geometry)
    old_unassigned = old.iloc[322].geometry
    new_delhi = equal_area.loc['07'].geometry
    report = {
        'schema_version': 1, 'checked_on': '2026-11-29', 'status': 'pass_approximate_state_framework',
        'scope': 'Independent output/source equality, geometry validity, 35 identities, 28 states/7 UTs, overlaps, geographic placement and comparison against SOI. Official historical atlas pages separately reviewed. Does not certify exact dates, shorelines or every boundary segment.',
        'format_checks': format_checks, 'source_equality_checks': source_checks,
        'independent_reference': {'name': 'SOI_States.parquet',
            'sha256': hashlib.sha256(a.soi.read_bytes()).hexdigest(),
            'role': 'Independent current-coordinate comparison; current boundaries are regrouped for the 2001 state framework, not used to invent historic survey dates'},
        'reference_comparisons': comparison, 'interstate_overlaps': overlaps,
        'temporary_comparison_repairs': {'reference': reference_repairs,
            'projected_output': projected_output_repairs,
            'note': 'Only temporary EPSG:6933 comparison copies repaired. Published EPSG:4326 GIS remains valid and unchanged.'},
        'placement_controls': probe_results,
        'control_sources': ['https://metnet.imd.gov.in/imddir/obs_result_details.php?field1=42182',
                            'https://dwiep.ncscm.res.in/Island/IslandDirectory'],
        'control_selection_note': 'Use the 13 previously acquired NCSCM inhabited-island coordinates, not rounded town coordinates. An initial rounded Minicoy probe (73.049, 8.284) fell outside the narrow land footprint; no geometry was moved to include it.',
        'delhi_comparison': {
            'old_unassigned_iou': round(old_unassigned.intersection(delhi_ref).area / old_unassigned.union(delhi_ref).area, 6),
            'replacement_iou': round(new_delhi.intersection(delhi_ref).area / new_delhi.union(delhi_ref).area, 6),
            'old_unassigned_max_boundary_difference_m': round(old_unassigned.hausdorff_distance(delhi_ref), 2),
            'replacement_max_boundary_difference_m': round(new_delhi.hausdorff_distance(delhi_ref), 2)},
        'remaining_limits': ['Only the 2001 framework is published as a new GIS edition.',
            '1941-1991 originals are not re-georeferenced or silently relabelled.',
            'Island minor-feature omissions and source dates remain as documented in the existing SRTM release.',
            'Current SOI agreement is a placement check, not historical line certification.',
            'Original district identifiers are not validated by this state dissolve.'],
    }
    (output / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'status': report['status'], 'features': 35, 'delhi': report['delhi_comparison'],
                      'interstate_overlap_pairs': len(overlaps)}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['output', 'districts', 'islands', 'soi', 'historical']:
        p.add_argument('--' + name, type=Path, required=True)
    main(p.parse_args())
