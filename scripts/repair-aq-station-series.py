#!/usr/bin/env python3
"""Reassign site_5124 without altering recorded station-level observations.

Rebuild affected daily aggregates from the preserved published station means.
Unrelated dates and places stay byte-identical. Hour-of-day grids cannot be
recovered from daily means, so affected grids are withheld, never approximated.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from aq_national import write_national, write_series_index, write_summary

ROOT = Path(__file__).resolve().parents[1]
AFFECTED = {'hisar-haryana', 'chamarajanagar-karnataka', 'state-6', 'state-29', 'india'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(',', ':'), ensure_ascii=True), encoding='utf-8')


def aggregate(values, units):
    cities = defaultdict(list)
    for sid, value in values.items():
        unit = units.get(sid, {})
        if value is not None and unit.get('city'):
            cities[unit['city']].append(value)
    rows, states = {}, defaultdict(list)
    city_states = {u['city']: u.get('state') for u in units.values() if u.get('city')}
    for city, vals in cities.items():
        rows[city] = (sum(vals) / len(vals), len(vals))
        if city_states.get(city):
            states['state-' + city_states[city]].append(rows[city])
    for state, vals in states.items():
        rows[state] = (sum(v[0] for v in vals) / len(vals), sum(v[1] for v in vals))
    vals = [rows[c] for c in cities]
    if vals:
        rows['india'] = (sum(v[0] for v in vals) / len(vals), sum(v[1] for v in vals))
    return rows


def repair(data):
    units = read(data / 'coverage.json')['stationUnit']
    assert units['site_5124']['city'] == 'chamarajanagar-karnataka'
    assert units['site_5124']['state'] == '29'
    matrices = sorted((data / 'daily').glob('*-????.json'))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in matrices}
    pending, affected_dates = {}, defaultdict(list)
    for path in matrices:
        matrix = read(path)
        if 'site_5124' not in matrix['stations']:
            continue
        ix = matrix['stations'].index('site_5124')
        pollutant, year = matrix['pollutant'], str(matrix['year'])
        for day, values in zip(matrix['t'], matrix['v']):
            if values[ix] is None:
                continue
            affected_dates[pollutant].append(day)
            rebuilt = aggregate(dict(zip(matrix['stations'], values)), units)
            for place in AFFECTED:
                target = data / 'series' / place / (year + '.json')
                if target not in pending:
                    pending[target] = read(target) if target.exists() else {}
                doc = pending[target]
                old = doc.get(pollutant, {'t': [], 'v': [], 'n': []})
                table = dict(zip(old['t'], zip(old['v'], old['n'])))
                if place in rebuilt:
                    value, monitors = rebuilt[place]
                    table[day] = (round(value, 2 if pollutant == 'CO' else 1), monitors)
                else:
                    table.pop(day, None)
                dates = sorted(table)
                doc[pollutant] = {'t': dates, 'v': [table[d][0] for d in dates],
                                  'n': [table[d][1] for d in dates]}
    for path, doc in pending.items():
        write(path, doc)
    for place in AFFECTED:
        folder = data / 'series' / place
        index_path = folder / 'index.json'
        index = read(index_path) if index_path.exists() else {'id': place, 'name': 'Chamarajanagar'}
        index['years'] = sorted(p.stem for p in folder.glob('????.json'))
        index.pop('cycle', None)
        index['correction_note'] = ('Station assignment corrected 12 Dec 2026. Daily aggregates use preserved '
                                    'station means. Hour-of-day summaries are withheld until the historical '
                                    'hourly archive is reprocessed with the corrected assignment.')
        write(index_path, index)
    assert hashes == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in matrices}
    write_national(str(data))
    write_series_index(str(data))
    write_summary(str(data), str(ROOT))
    return {'station': 'site_5124', 'corrected_on': '2026-12-12',
            'affected_places': sorted(AFFECTED), 'affected_dates': dict(affected_dates),
            'station_matrix_sha256': hashes, 'raw_station_values_changed': False,
            'precision': 'Daily aggregates recomputed from published station means, at their recorded precision.',
            'hourly_cycles': 'Withheld for affected places; daily data cannot reconstruct hourly cycles.'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', type=Path, default=ROOT / 'docs/projects/air-quality/data')
    args = ap.parse_args()
    report = repair(args.data)
    write(ROOT / 'data/air-quality/station-reassignment-audit.json', report)
    print({key: len(days) for key, days in report['affected_dates'].items()})
