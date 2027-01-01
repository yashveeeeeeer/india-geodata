"""Reviewed station identities are independent of a usable map coordinate."""
import json
import math
import re
from pathlib import Path

CORRECTIONS = Path(__file__).resolve().parents[1] / 'data/air-quality/station-corrections.json'


def located(row):
    return all(isinstance(row.get(k), (int, float)) and math.isfinite(row[k])
               for k in ('lat', 'lon'))


def apply_corrections(stations):
    corrections = json.loads(CORRECTIONS.read_text(encoding='utf-8'))
    result = []
    for station in stations:
        row = dict(station)
        if row['id'] in corrections:
            row.update(corrections[row['id']])
        result.append(row)
    return result


def build_cities(stations):
    cities = {}
    for row in stations:
        key = re.sub(r'[^a-z0-9]+', '-', row['city'].lower() + '-' + row['state'].lower()).strip('-')
        city = cities.setdefault(key, {'id': key, 'name': row['city'], 'state': row['state'],
                                       'lat': 0, 'lon': 0, 'n': 0, '_located': 0})
        city['n'] += 1
        if located(row):
            city['lat'] += row['lat']
            city['lon'] += row['lon']
            city['_located'] += 1
    for city in cities.values():
        n = city.pop('_located')
        for key in ('lat', 'lon'):
            city[key] = round(city[key] / n, 5) if n else None
        if not n:
            city['coordinate_status'] = 'unverified'
    return sorted(cities.values(), key=lambda c: (-c['n'], c['name']))


def station_lookup(stations):
    """Only match names that identify one registry ID, with or without operator."""
    exact, loose = {}, {}
    for row in stations:
        name = row.get("name")
        if not name:
            continue
        for index, label in ((exact, name), (loose, name.rsplit(" - ", 1)[0])):
            key = re.sub("[^a-z0-9]", "", label.lower())
            if key:
                index.setdefault(key, set()).add(row["id"])
    ambiguous = {name: ids for name, ids in exact.items() if len(ids) > 1}

    def unique(index):
        return {key: next(iter(ids)) for key, ids in index.items() if len(ids) == 1}

    return unique(exact), unique(loose), ambiguous
