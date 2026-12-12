import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TelecomSnapshot(unittest.TestCase):
    def test_counts_coverage_and_join(self):
        with (ROOT / 'data/infrastructure/telecom/up-dbn-2026-09-30/up-dbn-2026-09-30.csv').open() as f:
            rows = list(csv.DictReader(f))
        districts = {str(g['properties']['lgd']): g['properties']['name'] for g in json.loads((ROOT / 'docs/maps/data/districts.topo.json').read_text())['objects']['districts']['geometries'] if str(g['properties']['state_lgd']) == '9'}
        self.assertEqual(len(rows), 75)
        self.assertEqual({r['district_lgd']: r['district_name'] for r in rows}, districts)
        reported = [r for r in rows if r['reporting_status'] == 'reported']
        self.assertEqual(len(reported), 25)
        self.assertEqual(sum(int(r['towers_commissioned']) for r in reported), 270)
        self.assertEqual(sum(int(r['villages_covered']) for r in reported), 365)
        for row in rows:
            self.assertEqual(row['as_of'], '2026-09-30')
            if row['reporting_status'] == 'not_listed':
                self.assertEqual((row['towers_commissioned'], row['villages_covered']), ('', ''))
        sonbhadra = next(r for r in reported if r['district_lgd'] == '184')
        self.assertEqual((sonbhadra['towers_commissioned'], sonbhadra['villages_covered']), ('113', '147'))
