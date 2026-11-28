import importlib.util
import unittest
from pathlib import Path

import shapely
from shapely.geometry import mapping, box, Polygon

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("earth_science", ROOT / "scripts/build-earth-science.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def glacier(identifier, geometry):
    return {"type": "Feature", "geometry": mapping(geometry),
            "properties": {"rgi_id": identifier, "src_date": "2001-01-01T00:00:00"}}


def quake(identifier, coordinates, stamp=946684800000):
    return {"type": "Feature", "id": identifier,
            "geometry": {"type": "Point", "coordinates": coordinates},
            "properties": {"time": stamp, "updated": stamp, "type": "earthquake", "mag": None}}


class EarthScienceTests(unittest.TestCase):
    def test_precision_repairs_reject_substantial_boundary_changes(self):
        tiny = Polygon([(0, 0), (1, 0), (1, 1), (0.5, 1), (0.5, 1.001), (0.5, 1), (0, 1), (0, 0)])
        large = Polygon([(0, 0), (1, 0), (1, 1), (0.5, 1), (0.5, 2), (0.5, 1), (0, 1), (0, 0)])
        self.assertFalse(tiny.is_valid)
        fixed = module.repair_precision(tiny)
        self.assertTrue(fixed.is_valid)
        self.assertTrue(fixed.equals(box(0, 0, 1, 1)))
        self.assertIsNone(module.repair_precision(large))

    def test_whole_cross_border_glaciers_and_invalid_records(self):
        features = [glacier("inside", box(1, 1, 2, 2)), glacier("cross", box(9, 9, 11, 11)),
                    glacier("outside", box(15, 15, 16, 16)),
                    glacier("invalid", Polygon([(1, 1), (2, 2), (1, 2), (2, 1), (1, 1)]))]
        features.append(features[0])
        frame, report, excluded = module.select_glaciers(features, box(0, 0, 10, 10))
        self.assertEqual(frame.rgi_id.tolist(), ["cross", "inside"])
        self.assertTrue(frame.geometry.iloc[0].equals(box(9, 9, 11, 11)))
        self.assertEqual(frame.crosses_india_outline.tolist(), [True, False])
        self.assertEqual(report["identical_id_duplicates_removed"], 1)
        self.assertEqual(report["invalid_geometry_excluded"], 1)
        self.assertEqual(report["outside_india_outline_excluded"], 1)
        self.assertEqual(excluded, [{"id": "invalid", "reason": "invalid_or_nonpolygon", "bbox_intersects_india": True}])

    def test_distinct_earthquakes_at_same_location_are_retained(self):
        a = quake("a", [1, 2, 12.5])
        features = [a, a, quake("b", [1, 2, 20]), quake("outside", [20, 20, 3])]
        frame, report, excluded = module.select_earthquakes(features, box(0, 0, 10, 10), "2001-01-01T00:00:00Z")
        self.assertEqual(frame.event_id.tolist(), ["a", "b"])
        self.assertEqual(frame.depth_km.tolist(), [12.5, 20])
        self.assertFalse(shapely.has_z(frame.geometry.array).any())
        self.assertEqual(report["missing_magnitudes"], 2)
        self.assertEqual(report["identical_id_duplicates_removed"], 1)
        self.assertEqual(report["outside_india_outline_excluded"], 1)
        self.assertEqual(excluded, [])
        with self.assertRaises(AssertionError):
            module.select_earthquakes([a, quake("a", [1, 2, 30])], box(0, 0, 10, 10), "2001-01-01T00:00:00Z")
        with self.assertRaises(AssertionError):
            module.select_earthquakes([quake("cutoff", [1, 2, 3], 978307200000)], box(0, 0, 10, 10), "2001-01-01T00:00:00Z")

    def test_published_editions_cannot_be_replaced_or_duplicated(self):
        old = {"id": "first", "collection": "glaciers", "content_sha256": "abc", "version": "first"}
        changed = {**old, "content_sha256": "different"}
        duplicate = {**old, "id": "later", "version": "later"}
        new = {**duplicate, "content_sha256": "changed"}
        self.assertEqual(module.retain_editions([old], [old, duplicate]), [old])
        self.assertEqual(module.retain_editions([old], [new]), [old, new])
        with self.assertRaises(AssertionError):
            module.retain_editions([old], [changed])


if __name__ == "__main__":
    unittest.main()
