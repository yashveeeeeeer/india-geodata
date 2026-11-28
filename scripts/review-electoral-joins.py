"""Rebuild the explicit cross-archive evidence for otherwise unmatched names.

Both archives must independently agree on state, election year, seat number,
candidate and votes. One must already pass the boundary name check. The other
must refer to exactly the same numbered boundary. No fuzzy matching is used.
"""
import argparse
import importlib.util
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('electoral_gis', ROOT/'scripts/build-electoral-gis.py')
gis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gis)


def corroborate(frames, boundaries):
    def identity(row):
        return (gis.state(row['state']), row['year'], row['level'], row['seat_no'],
                gis.norm(row['candidate']), row['votes'])

    indices = {}
    for slug, frame in frames.items():
        index = {}
        for row in frame.to_dict('records'):
            if row['result_issue'] or pd.isna(row['votes']):
                continue
            boundary, _ = boundaries.match(row)
            if boundary:
                index.setdefault(identity(row), []).append((row, boundary))
        indices[slug] = index

    output = []
    for slug, frame in frames.items():
        peer = 'bhavnani' if slug == 'tcpd' else 'tcpd'
        for row in frame.to_dict('records'):
            if row['result_issue']:
                continue
            boundary, reason = boundaries.match(row)
            if boundary or not reason.startswith('name mismatch: boundary is '):
                continue
            matches = indices[peer].get(identity(row), [])
            if len(matches) != 1:
                continue
            other, accepted = matches[0]
            if accepted['boundary_name'] != reason.removeprefix('name mismatch: boundary is '):
                continue
            if gis.state(row['state']) == 'andhrapradesh' and row['year'] == 2014:
                continue
            output.append({k: row[k] for k in ['source_file','source_row','state','year',
                'level','seat_no','constituency','candidate','party','votes']} | {
                'boundary_id': accepted['boundary_id'], 'boundary_name': accepted['boundary_name'],
                'corroborating_file': other['source_file'], 'corroborating_row': int(other['source_row']),
                'corroborating_constituency': other['constituency']})
    if not output:
        return pd.DataFrame(columns=['source_file','source_row','state','year','level',
            'seat_no','constituency','candidate','party','votes','boundary_id',
            'boundary_name','corroborating_file','corroborating_row','corroborating_constituency'])
    return pd.DataFrame(output).sort_values(['source_file','source_row'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--source-dir', type=Path, default=ROOT/'.cache/electoral-results')
    parser.add_argument('--output', type=Path, default=ROOT/'data/electoral/results/verified-joins.csv')
    args = parser.parse_args()
    boundary = gis.Boundaries(json.loads(args.inputs.read_text(encoding='utf-8')), reviewed_path=None)
    frames = {}
    for slug, pattern in [('tcpd','*.csv.gz'),('bhavnani','*.dta')]:
        frames[slug] = pd.concat([gis.winners(path,slug)[0]
            for path in sorted((args.source_dir/slug).glob(pattern))], ignore_index=True)
    reviewed = corroborate(frames, boundary)
    reviewed.to_csv(args.output, index=False)
    print(f'{len(reviewed)} joins corroborated')


if __name__ == '__main__':
    main()
