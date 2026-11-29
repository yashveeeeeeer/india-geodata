"""Prepare fixed research geometry for existing cached nightlights checks."""
import argparse
import hashlib
import json
from pathlib import Path
import geopandas as gpd


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--registry', type=Path, required=True)
    p.add_argument('--metadata', type=Path, required=True)
    a = p.parse_args()
    metadata = json.loads(a.metadata.read_text(encoding='utf-8'))
    assert sha(a.input) == metadata['input_sha256']
    entry = metadata['edition']
    frame = gpd.read_parquet(a.input)
    for key, value in metadata.get('identity', {}).items():
        assert key not in frame.columns or frame[key].eq(value).all(), key
        frame[key] = value
    assert frame.crs.to_epsg() == 4326 and frame.is_valid.all() and not frame.is_empty.any()
    assert len(frame) == entry['rows'] and not frame[['state_code', 'pc_no']].duplicated().any()
    frame['state'] = entry['region']
    frame['verified_election_year'] = 2004
    frame['fixed_boundary_series'] = True
    frame['geometry_status'] = entry['caution']
    frame['boundary_edition'] = entry['id']
    frame['region_id'] = entry['id'] + ':' + frame.state_code + ':' + frame.pc_no.astype(str)
    frame['source_id'] = frame.pc_no.astype(str)
    frame['region_name'] = frame.pc_name
    frame['state_name'] = frame.state
    if 'geometry_repaired' in frame:
        assert frame.geometry_repaired.isin([True, False]).all()
    else:
        frame['geometry_repaired'] = False
    frame['status'] = 'computed'
    frame['area_km2'] = frame.to_crs(6933).area / 1e6
    assert frame.geometry.iloc[0].wkb == gpd.read_parquet(a.input).geometry.iloc[0].wkb
    a.output.mkdir(parents=True, exist_ok=True)
    for dirname in ['geometry', 'monthly-geometry']:
        target = a.output / dirname
        target.mkdir(exist_ok=True)
        frame.to_parquet(target / (entry['id'] + '.parquet'), index=False)
    entry.update(available=True, computed_regions=len(frame), prepared_file=entry['id']+'.parquet',
                 prepared_sha256=sha(a.output/'geometry'/(entry['id']+'.parquet')),
                 bounds=frame.total_bounds.tolist())
    previous = json.loads(a.registry.read_text(encoding='utf-8'))['editions']
    assert entry['id'] not in {e['id'] for e in previous}
    for item in previous:
        item['reuse_original_level'] = 'unchanged'
    for dirname, entries in [('geometry', [*previous, entry]), ('monthly-geometry', [entry])]:
        (a.output/dirname/'editions.json').write_text(json.dumps({'editions':entries}, indent=2)+'\n', encoding='utf-8')
    (a.output/'boundary-build.json').write_text(json.dumps({'edition':entry, 'input_sha256':sha(a.input),
        'code_sha256':sha(__file__), 'publication_status':'not_published'}, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(entry))


if __name__ == '__main__':
    main()
