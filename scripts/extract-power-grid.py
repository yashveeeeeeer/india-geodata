"""Extract mapped power lines, cables and substations without inventing geometry."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import geopandas as gpd
import osmium
import shapely

POWER = ('line', 'cable', 'substation')
FIELDS = ('name', 'name:en', 'ref', 'operator', 'owner', 'voltage', 'frequency',
          'circuits', 'cables', 'wires', 'substation', 'location', 'construction',
          'disused', 'abandoned', 'start_date', 'source')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def extract(source, output, date, include_minor_lines=False):
    selected_power = POWER + (('minor_line',) if include_minor_lines else ())
    output.mkdir(parents=True, exist_ok=True)
    reduced = output / ('power-' + date + '.osm.pbf')
    source_hash = sha(source)
    receipt = reduced.with_suffix('.source.json')
    if reduced.exists():
        cached = json.loads(receipt.read_text())
        assert cached['source_sha256'] == source_hash and cached['subset_sha256'] == sha(reduced)
        assert cached.get('selected_power_tags', list(POWER)) == list(selected_power), 'Cached extract has different power tags; use a separate output folder'
    else:
        print('Selecting power objects: ' + date, flush=True)
        with osmium.BackReferenceWriter(reduced, source, relation_depth=3) as writer:
            for obj in osmium.FileProcessor(source).with_filter(osmium.filter.TagFilter(*[('power', p) for p in selected_power])):
                writer.add(obj)
        receipt.write_text(json.dumps({'source_sha256': source_hash, 'subset_sha256': sha(reduced), 'selected_power_tags': list(selected_power)}))
    factory = osmium.geom.WKBFactory()
    rows, candidates, errors, relations = {}, {}, {}, {}

    def record(obj, identifier, geometry):
        tags = dict(obj.tags)
        if tags.get('power') not in selected_power:
            return
        row = {'feature_id': identifier, 'osm_type': identifier.split('/')[0],
               'osm_id': identifier.split('/')[1], 'power': tags['power'],
               'source_date': date, 'osm_url': 'https://www.openstreetmap.org/' + identifier,
               'osm_version': obj.version, 'osm_updated_utc': obj.timestamp.isoformat(),
               **{field.replace(':', '_'): tags.get(field, '') for field in FIELDS},
               'tags_json': json.dumps(tags, ensure_ascii=False, sort_keys=True), 'geometry': geometry}
        if identifier in rows:
            assert rows[identifier]['geometry'].equals(geometry), 'Conflicting OSM geometry'
        rows[identifier] = row

    print('Building geometry: ' + date, flush=True)
    for obj in osmium.FileProcessor(reduced).with_areas().with_filter(osmium.filter.TagFilter(*[('power', p) for p in selected_power])):
        tags = dict(obj.tags)
        if obj.is_area():
            identifier = ('way/' if obj.from_way() else 'relation/') + str(obj.orig_id())
            if tags['power'] != 'substation':
                continue
            try:
                record(obj, identifier, shapely.from_wkb(factory.create_multipolygon(obj)))
            except (RuntimeError, ValueError) as exc:
                errors[identifier] = str(exc)
        else:
            kind = 'node' if obj.is_node() else 'way' if obj.is_way() else 'relation'
            identifier = kind + '/' + str(obj.id)
            candidates[identifier] = tags
            try:
                if obj.is_node() and tags['power'] == 'substation':
                    record(obj, identifier, shapely.from_wkb(factory.create_point(obj)))
                elif obj.is_way() and tags['power'] in ('line', 'cable', 'minor_line'):
                    record(obj, identifier, shapely.from_wkb(factory.create_linestring(obj)))
                elif obj.is_way() and tags['power'] == 'substation' and not obj.is_closed():
                    errors[identifier] = 'Open substation way; no closed polygon in the source'
                elif obj.is_relation():
                    relations[identifier] = {'type': tags.get('type'), 'members': [m.type + '/' + str(m.ref) for m in obj.members]}
                    if tags.get('type') == 'route':
                        errors[identifier] = 'Route grouping omitted; member ways are exported separately when tagged as power lines or cables'
            except (RuntimeError, ValueError) as exc:
                errors[identifier] = str(exc)
    excluded = []
    for identifier, tags in sorted(candidates.items()):
        if identifier not in rows:
            reason = errors.get(identifier, 'No supported physical geometry; open substation ways and non-area relations are not converted to invented polygons')
            excluded.append({'feature_id': identifier, 'power': tags['power'], 'reason': reason,
                             'relation': relations.get(identifier)})
    frame = gpd.GeoDataFrame(list(rows.values()), crs='EPSG:4326').sort_values('feature_id').reset_index(drop=True)
    assert frame.feature_id.is_unique
    assert set(rows) <= set(candidates)
    assert len(candidates) == len(frame) + len(excluded)
    frame.to_parquet(output / ('power-' + date + '.parquet'), index=False)
    report = {'source_sha256': source_hash, 'source_date': date,
              'source_candidate_count': len(candidates), 'assembled_features': len(frame),
              'unassembled_count': len(excluded), 'excluded_records': excluded,
              'geometry_counts': dict(Counter(frame.geom_type)), 'power_counts': dict(Counter(frame.power)),
              'invalid_geometry_count': int((~frame.is_valid).sum()), 'subset_sha256': sha(reduced)}
    if include_minor_lines:
        report['selected_power_tags'] = list(selected_power)
    (output / ('power-' + date + '-extraction.json')).write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'excluded_records'}), flush=True)
    return frame, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--date', required=True)
    parser.add_argument('--include-minor-lines', action='store_true')
    args = parser.parse_args()
    extract(args.source, args.output, args.date, args.include_minor_lines)
