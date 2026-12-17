"""Check the archive sizes, observation keys and ring repair for the earlier VIIRS panel."""

import csv
import hashlib
import json
from pathlib import Path
import sys
import unittest

from shapely.geometry import MultiPolygon, Polygon, mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_viirs_districts import METADATA, checked_geometry, repair


class AnnualDistrictMaps(unittest.TestCase):
    def test_shared_vertex_in_ring(self):
        # A hole connected to the exterior at a single vertex.
        original = MultiPolygon([Polygon([(0, 0), (5, 0), (5, 5), (0, 5),
                                         (0, 2), (2, 3), (2, 1), (0, 2), (0, 0)]),
                                 Polygon([(6, 0), (7, 0), (7, 1), (6, 0)])])
        feature = {"type": "Feature",
                   "properties": {"district_id": "617", "district_name": "Cuddalore",
                                  "state_name": "Tamil Nadu", "year": 2012, "sum": 0},
                   "geometry": mapping(original)}
        # Include the line separators used by the archived GeoJSON.
        row = json.dumps(feature)
        source = ('{"type":"FeatureCollection","features":[\n' + row + '\n]}').encode()
        result = repair(source, 2012, hashlib.sha256(source).hexdigest())
        self.assertEqual(json.loads(result)["features"][0]["properties"], feature["properties"])
        self.assertTrue(checked_geometry(original).is_valid)
        self.assertTrue(checked_geometry(original).boundary.equals(original.boundary))
        with self.assertRaises(ValueError):
            repair(source, 2013, hashlib.sha256(source).hexdigest())
        with self.assertRaises(ValueError):
            repair(source, 2012, "wrong digest")

    def test_panel_count_and_annual_pairs(self):
        files = {r["filename"]: r for r in json.loads(METADATA.read_bytes())["files"]}
        panel = "nightlights_district_panel.csv"
        with (METADATA.parent / panel).open(encoding="utf-8-sig", newline="") as stream:
            keys = [(row["district_id"], int(row["year"])) for row in csv.DictReader(stream)]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(keys), files[panel]["row_count"])
        districts = {code for code, year in keys}
        self.assertEqual(len(districts), 641)
        self.assertEqual(set(keys), {(code, y) for code in districts for y in range(2012, 2025)})
        for year in range(2012, 2025):
            name = f"nightlights_districts_{year}.geojson"
            original, checked = files[name], files["cleaned-" + name]
            self.assertEqual(original["row_count"], len(districts))
            self.assertEqual(checked["row_count"], len(districts))
            self.assertNotEqual(original["sha256"], checked["sha256"])


if __name__ == "__main__":
    unittest.main()
