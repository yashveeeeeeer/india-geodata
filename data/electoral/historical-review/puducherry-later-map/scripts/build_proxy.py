"""Build the reviewed later-map proxy from source subsets and recorded vertices."""
import argparse
from pathlib import Path
from proxy_common import candidate_frame, digest, geometry_digest, write

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--evidence', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
frame = candidate_frame(args.evidence)
parquet = args.output / 'puducherry-later-map-proxy.parquet'
geojson = args.output / 'puducherry-later-map-proxy.geojson'
frame.to_parquet(parquet, index=False)
frame.to_file(geojson, driver='GeoJSON')
write(args.output / 'build.json', {
    'label': frame.edition_label.iloc[0], 'private_candidate': False,
    'features': len(frame), 'valid': bool(frame.geometry.is_valid.all()),
    'geometry_wkb_sha256': geometry_digest(frame.geometry.iloc[0]),
    'outputs': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in [parquet, geojson]},
    'historical_geography_complete': False, 'nightlights_calculated': False,
})
print(str(parquet.resolve()))
