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
