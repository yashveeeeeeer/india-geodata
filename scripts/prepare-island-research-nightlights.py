"""Prepare the two reviewed island footprints with their individual territory names."""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys
import geopandas as gpd


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repository', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--metadata', type=Path, required=True)
    p.add_argument('--registry', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    assert not (args.output/'boundary-build.json').exists(), 'Existing build is never overwritten'
    subprocess.run([sys.executable, str(args.repository/'scripts/prepare-research-nightlights.py'),
        '--input', str(args.candidate), '--metadata', str(args.metadata),
        '--registry', str(args.registry), '--output', str(args.output)], check=True)
    build = json.loads((args.output/'boundary-build.json').read_text())
    entry = build['edition']
    source = gpd.read_parquet(args.candidate).set_index('state_code')
    for folder in ['geometry', 'monthly-geometry']:
        path = args.output/folder/entry['prepared_file']
        frame = gpd.read_parquet(path)
        names = frame.state_code.map({'U06':'Lakshadweep', 'U01':'Andaman and Nicobar Islands'})
        assert names.notna().all()
        frame['state'] = names
        frame['state_name'] = names
        for row in frame.itertuples(): assert row.geometry.wkb == source.loc[row.state_code].geometry.wkb
        frame.to_parquet(path, index=False)
        updated_hash = sha(path)
        registry = json.loads((args.output/folder/'editions.json').read_text())
        for item in registry['editions']:
            if item['id'] == entry['id']: item['prepared_sha256'] = updated_hash
        (args.output/folder/'editions.json').write_text(json.dumps(registry, indent=2)+'\n')
    assert sha(args.output/'geometry'/entry['prepared_file']) == updated_hash
    entry['prepared_sha256'] = updated_hash
    build['territory_metadata_code_sha256'] = sha(Path(__file__))
    (args.output/'boundary-build.json').write_text(json.dumps(build, indent=2)+'\n')
    print('Prepared geometry SHA256:', updated_hash)


if __name__ == '__main__': main()
