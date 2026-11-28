import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon, box

spec = importlib.util.spec_from_file_location("osm_polygons", Path(__file__).resolve().parents[1] / "scripts/build-osm-polygons.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PolygonChecks(unittest.TestCase):
    def test_existing_edition_labels_keep_utf8_text_on_windows(self):
        expected = {"version": "वर्ष · données", "source": "OpenStreetMap contributors"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "editions.json"
            path.write_text(json.dumps(expected, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(module.read_json(path), expected)

    def frame(self, ids, geometries, layers=None):
        return gpd.GeoDataFrame({"osm_id": ids, "name": ["Example"] * len(ids),
            "fclass": ["park"] * len(ids), "source_layer": layers or ["pois"] * len(ids),
            "source_zone": ["test"] * len(ids)}, geometry=geometries, crs=4326)

    def test_duplicate_layers_and_region_copies_publish_one_geometry(self):
        shape = box(1, 1, 2, 2)
        frame = self.frame(["1", "1", "2"], [shape, MultiPolygon([shape]), shape], ["pois", "landuse", "pois"])
        clean, report = module.clean(frame, box(0, 0, 10, 10))
        self.assertEqual(len(clean), 1)
        self.assertEqual(report["duplicate_geometry_rows_removed"], 2)
        self.assertTrue(clean.boundary_id.is_unique)

    def test_conflicting_ids_invalid_shapes_and_existing_coverage_are_withheld(self):
        invalid = Polygon([(1, 1), (2, 2), (1, 2), (2, 1), (1, 1)])
        frame = self.frame(["same", "same", "invalid", "outside", "existing", "keep"],
            [box(1, 1, 2, 2), box(2, 2, 3, 3), invalid, box(20, 20, 21, 21), box(4, 4, 6, 6), box(8, 8, 9, 9)])
        clean, report = module.clean(frame, box(0, 0, 10, 10), box(5, 5, 7, 7))
        self.assertEqual(clean.osm_id.tolist(), ["keep"])
        self.assertEqual(report["conflicting_source_id_rows_excluded"], 2)
        self.assertEqual(report["existing_coverage_excluded"], 1)
        self.assertEqual(report["outside_country_outline_excluded"], 1)
        self.assertEqual(report["invalid_or_nonpolygon_excluded"], 1)

    def test_date_alone_does_not_create_a_new_content_version(self):
        clean, _ = module.clean(self.frame(["1"], [box(1, 1, 2, 2)]), box(0, 0, 10, 10))
        digest = module.content_digest(clean)
        clean["snapshot_date"] = "2030-01-01"
        self.assertEqual(module.content_digest(clean), digest)
        clean.loc[0, "name"] = "Changed name"
        self.assertNotEqual(module.content_digest(clean), digest)


if __name__ == "__main__":
    unittest.main()
