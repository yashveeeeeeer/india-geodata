import json
import hashlib
from pathlib import Path
import unittest
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'data/urban/municipal-boundaries/kolkata'


class KolkataWardTests(unittest.TestCase):
    def test_legacy_edition_has_only_141_valid_unique_wards(self):
        doc = json.loads((FOLDER / 'kolkata.geojson').read_text(encoding='utf-8'))
        self.assertEqual(doc['name'], 'Legacy wards 1–141')
        self.assertEqual(sorted(int(f['properties']['WARD']) for f in doc['features']), list(range(1, 142)))
        self.assertTrue(all(shape(f['geometry']).is_valid for f in doc['features']))
        ward = next(f for f in doc['features'] if f['properties']['WARD'] == '36')
        projected = transform(Transformer.from_crs(4326, 6933, always_xy=True).transform, shape(ward['geometry']))
        self.assertAlmostEqual(projected.area, 989409.39, places=2)

    def test_label_and_license_do_not_claim_current_wards(self):
        meta = json.loads((FOLDER / 'metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['license']['id'], 'CC-BY-SA-2.5-IN')
        self.assertEqual(meta['files'][0]['row_count'], 141)
        self.assertIn('Legacy', meta['title'])
        self.assertIn('absent', meta['description'])
        audit = json.loads((FOLDER / 'repair-audit.json').read_text())
        published = (FOLDER / 'kolkata.geojson').read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(hashlib.sha256(published).hexdigest(), audit['repaired_sha256'])


if __name__ == '__main__':
    unittest.main()
