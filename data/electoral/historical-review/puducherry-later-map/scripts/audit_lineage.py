"""Measure the interpreted Yanam lines and explicit clipping-mask end joins."""
import argparse
from pathlib import Path
import geopandas as gpd
from shapely.geometry import LineString, box
from shapely.ops import transform, unary_union
from proxy_common import TO_UTM, check_inputs, original_geometry, read, write

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--evidence', required=True, type=Path)
p.add_argument('--candidate', required=True, type=Path)
p.add_argument('--output', required=True, type=Path)
a = p.parse_args()
check_inputs(a.evidence)
paths = read(a.evidence / 'interpretation/geographic-vertices.json')['paths']
lineage = read(a.evidence / 'interpretation/segment-lineage.json')
source = original_geometry(a.evidence).intersection(box(82, 16.5, 82.5, 17))
candidate = gpd.read_parquet(a.candidate).geometry.iloc[0].intersection(box(82, 16.5, 82.5, 17))
boundary = transform(TO_UTM, candidate.boundary)
old = transform(TO_UTM, source.boundary)
west, east = paths['west'], paths['east']
joins = []
for name, coords in [('west_mask_end', [(80, west[0][1]), west[0]]),
                     ('east_mask_end', [east[-1], (84, east[-1][1])])]:
    # Intersect in source geographic coordinates to preserve the exact straight
    # mask segment used by construction. Project only the resulting segment.
    edge = candidate.boundary.intersection(LineString(coords))
    projected = transform(TO_UTM, edge)
    joins.append({'name': name, 'candidate_edge_m': projected.length,
                  'new_edge_beyond_original_1cm_buffer_m': projected.difference(old.buffer(0.01)).length,
                  'coordinates': list(edge.coords) if edge.geom_type == 'LineString' else edge.__geo_interface__,
                  'status': 'Clipping connector; not independently traced as an administrative boundary'})
trace_lines = []
for key, coords in paths.items():
    trace_lines.append(LineString(coords + [coords[0]]) if key in ['francetippa', 'iskitippah'] else LineString(coords))
seam = LineString([west[-1], east[0]])
supported = transform(TO_UTM, unary_union(trace_lines + [seam]))
unassigned = boundary.difference(unary_union([old, supported]).buffer(0.1))
report = {**lineage, 'mask_end_joins': joins,
          'unassigned_boundary_beyond_original_and_interpreted_lines_10cm_buffer_m': unassigned.length,
          'measurement_note': 'Metric lengths in UTM44. Near-line tolerance handles floating-point intersections; it is not positional accuracy.',
          'approval_status': 'Private candidate pending independent review',
          'draft_only_segments': 'No whole southern path is asserted to rely only on the 2023 draft: all four have visually corresponding grey district outlines on approved 2017-18 sheets. Straight sampled chords, closures, sheet seam and mask-end joins remain approximate and are measured separately.',
          'historical_status': 'The later-map outline does not settle the Census 2001 disputed 13 sq km or identify exact 2004 territory.'}
a.output.parent.mkdir(parents=True, exist_ok=True)
write(a.output, report)
print({'mask_end_joins': joins, 'unassigned_boundary_m': unassigned.length,
       'paths': [{k: r[k] for k in ['path', 'line_length_m', 'maximum_sampled_segment_m', 'closing_segment_m']} for r in lineage['paths']],
       'cross_sheet_join_m': lineage['cross_sheet_join_m']})
