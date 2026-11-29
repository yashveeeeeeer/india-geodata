"""Reuse existing crops after checking identical pixel windows for nearby bounds.

The restored Great Nicobar source coordinate extends about 6 cm beyond the old
study-bound metadata. It is still inside exactly the same cached pixels. This
wrapper checks that fact for every raster without altering a source or receipt.
"""
from pathlib import Path
import importlib.util, json, sys
import numpy as np
import rasterio
from rasterio.windows import Window

if '--repository' not in sys.argv:
    raise SystemExit('Specify --repository PATH along with the usual historical-nightlights build arguments.')
position = sys.argv.index('--repository')
REPO = Path(sys.argv[position+1])
del sys.argv[position:position+2]
check_only = '--check-extents-only' in sys.argv
if check_only: sys.argv.remove('--check-extents-only')
sys.path.insert(0, str(REPO/'scripts'))
from constituency_data import integer_window

spec = importlib.util.spec_from_file_location('existing_historical', REPO/'scripts/build-historical-nightlights.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = module.verified_crop
output = Path(sys.argv[sys.argv.index('--output')+1])
checks_path = output/'cached-extent-verification.json'
checks = json.loads(checks_path.read_text()) if checks_path.exists() else {}


def checked_crop(item, build, bounds):
    name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
    path = build/'crops'/f'{name}.tif'
    receipt = json.loads(path.with_suffix('.json').read_text())
    with rasterio.open(path) as src:
        requested = tuple(map(float, bounds))
        assert src.bounds.left <= requested[0] and src.bounds.bottom <= requested[1]
        assert src.bounds.right >= requested[2] and src.bounds.top >= requested[3]
        new_window = integer_window(requested, src.transform, src.width, src.height)
        old_window = integer_window(receipt['bounds'], src.transform, src.width, src.height)
        assert new_window == old_window == Window(0, 0, src.width, src.height)
        checks[name] = {'requested_study_bounds': requested,
            'cached_receipt_study_bounds': receipt['bounds'],
            'actual_cached_grid_bounds': list(src.bounds),
            'requested_extent_inside_cached_grid': True,
            'identical_full_integer_pixel_window': True,
            'window': [0, 0, src.width, src.height],
            'source_receipt_unchanged': True}
    values = None if check_only else original(item, build, receipt['bounds'])
    checks_path.write_text(json.dumps(checks, indent=2)+'\n')
    return values


if check_only:
    geometry = Path(sys.argv[sys.argv.index('--geometry')+1])
    verified = Path(sys.argv[sys.argv.index('--verified-build')+1])
    registry = json.loads((geometry/'editions.json').read_text())
    all_bounds = np.asarray([e['bounds'] for e in registry['editions'] if e['available']])
    bounds = (all_bounds[:,0].min(), all_bounds[:,1].min(), all_bounds[:,2].max(), all_bounds[:,3].max())
    before = json.loads(checks_path.read_text())
    for item in json.loads((REPO/'data/remote-sensing/nightlights-boundaries/sources.json').read_text()):
        checked_crop(item, verified, bounds)
    assert before == json.loads(checks_path.read_text()), 'Cached extent proof changed'
    print('All', len(checks), 'cached pixel-window proofs reproduced; no raster aggregation repeated.')
else:
    module.verified_crop = checked_crop
    module.main()
