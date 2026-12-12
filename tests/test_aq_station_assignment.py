import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from aq_station_metadata import apply_corrections, build_cities, located


def read(name):
    return json.loads((ROOT / 'docs/projects/air-quality/data' / name).read_text())


class StationAssignmentTests(unittest.TestCase):
    def test_unverified_coordinate_keeps_readings_and_city_identity(self):
        rows = apply_corrections([{'id': 'site_5124', 'name': 'Urban, Chamarajanagar - KSPCB',
                                  'city': 'Hisar', 'state': 'Haryana', 'lat': 29.14056, 'lon': 75.74494}])
        self.assertEqual(rows[0]['city'], 'Chamarajanagar')
        self.assertEqual(rows[0]['state'], 'Karnataka')
        self.assertFalse(located(rows[0]))
        city, = build_cities(rows)
        self.assertEqual(city['n'], 1)
        self.assertIsNone(city['lat'])
        self.assertEqual(city['id'], 'chamarajanagar-karnataka')

    def test_ingestion_does_not_drop_reviewed_station_when_coordinates_are_absent(self):
        spec = importlib.util.spec_from_file_location('stations', ROOT / 'scripts/build-aq-stations.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        stations, cities = module.build([{'station_id': 'site_5124', 'station_name': 'Urban, Chamarajanagar - KSPCB',
                                          'city_name': '', 'state_name': 'Karnataka'}])
        self.assertEqual(len(stations), 1)
        self.assertEqual(cities[0]['name'], 'Chamarajanagar')

    def test_published_2024_hisar_matches_only_hisar_station(self):
        matrix = read('daily/PM2.5-2024.json')
        ix = matrix['stations'].index('site_5057')
        other = matrix['stations'].index('site_5124')
        series = read('series/hisar-haryana/2024.json')['PM2.5']
        got = dict(zip(series['t'], series['v']))
        for day, row in zip(matrix['t'], matrix['v']):
            self.assertEqual(got.get(day), row[ix], day)
        self.assertEqual(got['2024-11-04'], 273.0)
        self.assertNotIn('2024-08-11', got)
        self.assertEqual(sum(row[other] is not None for row in matrix['v']), 365)
        self.assertEqual(sum(row[other] is not None and row[ix] is None for row in matrix['v']), 8)

    def test_reviewed_membership_and_unverified_pin(self):
        station = next(s for s in read('stations.json') if s['id'] == 'site_5124')
        self.assertEqual(station['state'], 'Karnataka')
        self.assertFalse(located(station))
        unit = read('coverage.json')['stationUnit']['site_5124']
        self.assertEqual(unit['city'], 'chamarajanagar-karnataka')
        self.assertEqual(unit['state'], '29')
        self.assertIsNone(unit['district'])
        self.assertNotIn('cycle', read('series/hisar-haryana/index.json'))

    def test_live_aggregation_prefers_reviewed_identity_and_preserves_input(self):
        spec = importlib.util.spec_from_file_location('live', ROOT / 'scripts/fetch-aq-latest.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        row = {'station': 'Urban, Chamarajanagar - KSPCB', 'city': 'Hisar', 'state': 'Haryana',
               'pollutant_id': 'PM2.5', 'avg_value': '50'}
        values, per_station, *_ = module.aggregate([row], read('cities.json'), read('stations.json'))
        self.assertIn('chamarajanagar-karnataka', values['PM2.5'])
        self.assertNotIn('hisar-haryana', values['PM2.5'])
        self.assertIn('site_5124', per_station['PM2.5'])
        self.assertEqual(row['city'], 'Hisar')


if __name__ == '__main__':
    unittest.main()
