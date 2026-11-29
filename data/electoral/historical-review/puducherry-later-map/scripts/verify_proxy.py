"""Verify the reviewed proxy and recompute recorded controls without network access."""
import argparse
from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point, box
from shapely.ops import transform
from proxy_common import (TO_UTM, check_inputs, digest, geometry_digest, original_geometry,
                          point_check, read, rebuild, refit_check, write)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--evidence', type=Path, required=True)
parser.add_argument('--candidate', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--source-maps', type=Path, help='Optional private source-map directory; checks known PDF hashes, copies none')
args = parser.parse_args()
manifest = check_inputs(args.evidence)
frame = gpd.read_parquet(args.candidate)
assert len(frame) == 1 and frame.crs.to_epsg() == 4326
geometry = frame.geometry.iloc[0]
assert geometry.is_valid and not geometry.is_empty
assert geometry.equals_exact(rebuild(args.evidence), 0)
assert frame.state_code.iloc[0] == 'U07' and int(frame.pc.iloc[0]) == 1
assert not bool(frame.exact_historical_geography.iloc[0])
source = original_geometry(args.evidence)
retained = sum(any(part.equals(candidate) for candidate in geometry.geoms)
               for part in source.geoms if part.centroid.x < 82)
assert retained == 18
overlap = sum(a.intersection(b).area for i, a in enumerate(geometry.geoms) for b in list(geometry.geoms)[i+1:])
assert overlap == 0
official = read(args.evidence / 'controls/official-institution-points.json')
official_checks = [point_check(geometry, row) for row in official['points']]
assert len(official_checks) == 59 and all(row['candidate_contains'] for row in official_checks)
inland = [point_check(geometry, row) for row in read(args.evidence / 'controls/additional-inland-points.json')['points']]
assert all(row['candidate_contains'] for row in inland)
boundary = [point_check(geometry, row) for row in read(args.evidence / 'controls/boundary-samples.json')['points']]
map_grids = {row['file']: refit_check(row, 'coordinates', 'ground')
             for row in read(args.evidence / 'controls/yanam-2023-registration.json')}
approved = read(args.evidence / 'controls/approved-registration-and-refinement.json')
map_grids.update({name: refit_check(row, 'control_pdf_xy', 'control_utm') for name, row in approved.items()})
map_checks = []
if args.source_maps:
    for row in read(args.evidence / 'sources.json')['sources']:
        if row.get('filename', '').lower().endswith('.pdf') and row.get('sha256'):
            candidates = list(args.source_maps.rglob(row['filename']))
            found = [p for p in candidates if digest(p) == row['sha256']]
            map_checks.append({'filename': row['filename'], 'matching_copy_found': bool(found)})
    assert all(row['matching_copy_found'] for row in map_checks), 'A requested source-map hash did not match'
region_counts = {name: 0 for name in ['PUDUCHERRY', 'KARAIKAL', 'MAHE', 'YANAM']}
for part in geometry.geoms:
    p = part.centroid
    name = 'YANAM' if p.x > 82 else 'MAHE' if p.x < 77 else 'KARAIKAL' if p.y < 11.2 else 'PUDUCHERRY'
    region_counts[name] += 1
assert region_counts == {'PUDUCHERRY': 13, 'KARAIKAL': 4, 'MAHE': 2, 'YANAM': 3}
report = {
    'label': frame.edition_label.iloc[0], 'private_candidate': False,
    'valid': True, 'features': 1, 'components': region_counts,
    'retained_non_yanam_components': retained, 'overlap_square_degrees': overlap,
    'source_interior_rings': sum(len(g.interiors) for g in source.geoms),
    'candidate_interior_rings': sum(len(g.interiors) for g in geometry.geoms),
    'geometry_wkb_sha256': geometry_digest(geometry), 'matches_reviewed_geometry': True,
    'area_sqkm_utm44': transform(TO_UTM, geometry).area / 1e6,
    'added_sqkm_utm44': transform(TO_UTM, geometry.difference(source)).area / 1e6,
    'removed_sqkm_utm44': transform(TO_UTM, source.difference(geometry)).area / 1e6,
    'yanam_sqkm_utm44': transform(TO_UTM, geometry.intersection(box(82, 16.5, 82.5, 17))).area / 1e6,
    'official_institution_controls': official_checks, 'additional_inland_controls': inland,
    'boundary_sample_checks': boundary, 'grid_consistency_checks': map_grids,
    'optional_source_map_checks': map_checks,
    'historical_status': read(args.evidence / 'identity.json')['historical_limit'],
    'exact_historical_completion': False, 'publication_approved': True,
    'limits': ['Point inclusion does not validate every boundary segment.',
               'Some map editions share source lineage.',
               'Kaduvanur OSM geometry has no verified independent underlying lineage.',
               'The Census 2001 17 sq km plus unassigned disputed 13 sq km issue remains unresolved.'],
}
args.output.parent.mkdir(parents=True, exist_ok=True)
write(args.output, report)
print('Verified later-map research proxy: 1 feature, 22 components, 59 official point checks. Historical gap remains.')
