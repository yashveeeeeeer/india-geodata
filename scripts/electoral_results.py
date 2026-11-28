#!/usr/bin/env python3
"""Verify mirrored election assets and reproduce the ECI winners extract.

python scripts/electoral_results.py verify --assets-dir .cache/electoral-results
python scripts/electoral_results.py winners SOURCE.csv OUTPUT.csv
"""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINNER_FIELDS = ['year', 'state', 'constituency', 'candidate', 'party', 'votes',
                 'runner_up_candidate', 'runner_up_party', 'runner_up_votes', 'margin']


def winners(source, destination):
    """Select the highest-vote candidate per reported seat; exclude NOTA.

    Fail on tied leaders, invalid votes or missing identifiers. Footer rows are
    retained in the original source but omitted from this separate derivative.
    Surat is not in report 33 and is deliberately not invented here.
    """
    groups = defaultdict(list)
    with Path(source).open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if not row['Candidate Name'].strip():
                continue
            if row['Candidate Name'].strip().upper() == 'NOTA':
                continue
            key = (row['State Name'].strip(), row['PC Name'].strip())
            if not all(key):
                raise ValueError('Candidate is missing a state or constituency')
            votes = int(row['Total'])
            if votes < 0:
                raise ValueError('Negative vote count')
            groups[key].append((votes, row))
    result = []
    for (state, seat), candidates in sorted(groups.items()):
        candidates.sort(key=lambda item: item[0], reverse=True)
        if len(candidates) < 2 or candidates[0][0] == candidates[1][0]:
            raise ValueError(f'Cannot infer a unique winner and runner-up: {state}, {seat}')
        (votes, first), (second_votes, second) = candidates[:2]
        result.append(dict(zip(WINNER_FIELDS, [2024, state, seat,
            first['Candidate Name'], first['Party Name'], votes,
            second['Candidate Name'], second['Party Name'], second_votes,
            votes - second_votes])))
    with Path(destination).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=WINNER_FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)
    return result


def verify(assets_dir):
    count = 0
    for metadata_path in sorted((ROOT / 'data/electoral/results').glob('*/metadata.json')):
        metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
        for entry in metadata['files']:
            path = Path(assets_dir) / metadata_path.parent.name / entry['filename']
            if path.stat().st_size != entry['size_bytes']:
                raise ValueError(f'Size mismatch: {path}')
            with path.open('rb') as stream:
                checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
            if checksum != entry['sha256']:
                raise ValueError(f'Checksum mismatch: {path}')
            count += 1
    print(f'Verified {count} files against the published metadata.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('verify')
    check.add_argument('--assets-dir', required=True, type=Path)
    extract = commands.add_parser('winners')
    extract.add_argument('source', type=Path)
    extract.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.command == 'verify':
        verify(args.assets_dir)
    else:
        print(f'Wrote {len(winners(args.source, args.destination))} reported constituency winners.')
