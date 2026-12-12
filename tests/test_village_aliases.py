import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VillageAliases(unittest.TestCase):
    def test_identity_dates_and_uncertainty(self):
        rows = json.loads((ROOT / 'data/administrative/village-name-changes/uttarakhand-2026/aliases.json').read_text())
        self.assertEqual(rows, json.loads((ROOT / 'docs/_data/uttarakhand_village_aliases.json').read_text()))
        self.assertEqual(len({r['record_id'] for r in rows}), 8)
        self.assertEqual({r['effective_date'] for r in rows}, {'2026-10-03'})
        self.assertEqual({r['notification_date'] for r in rows}, {'2026-08-27'})
        self.assertEqual(sum(r['polygon_match_status'] == 'matched' for r in rows), 6)
        self.assertEqual(rows[0]['polygon_match_status'], 'candidate')
        self.assertIsNone(rows[0]['lgd_village_code'])
        self.assertEqual(rows[-1]['source_village_code'], '056337')
        self.assertEqual(rows[-1]['polygon_objectid'], 353129)
        self.assertIsNone(rows[-1]['lgd_village_code'])
        self.assertEqual([r['district'] for r in rows if r['old_name'] == 'Chandpur'], ['Dehradun', 'Haridwar'])
