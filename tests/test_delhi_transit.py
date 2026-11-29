import importlib.util
import unittest
from pathlib import Path

import pandas as pd


def load(name):
    path = Path(__file__).resolve().parents[1] / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load("build-delhi-transit-gis")
verify = load("verify-delhi-transit-gis")


class TransitTests(unittest.TestCase):
    def test_numeric_sequence_preserves_vertices_and_string_ids(self):
        rows = pd.DataFrame({"shape_id": ["001"] * 3, "shape_pt_sequence": ["10", "1", "2"],
                             "shape_pt_lon": ["77.3", "77.1", "77.2"], "shape_pt_lat": ["28.3", "28.1", "28.2"]})
        result = build.shape_lines(rows)
        self.assertEqual(result.iloc[0].shape_id, "001")
        self.assertEqual(list(result.iloc[0].geometry.coords), [(77.1, 28.1), (77.2, 28.2), (77.3, 28.3)])
        rows.loc[0, "shape_pt_sequence"] = "1"
        with self.assertRaises(ValueError):
            build.shape_lines(rows)

    def test_single_location_is_retained_without_fabricating_a_line(self):
        rows = pd.DataFrame({"shape_id": ["a", "a"], "shape_pt_sequence": ["0", "1"],
                             "shape_pt_lon": ["77", "77"], "shape_pt_lat": ["28", "28"]})
        result = build.shape_lines(rows)
        self.assertEqual(len(result), 1)
        self.assertIsNone(result.iloc[0].geometry)
        self.assertEqual(result.iloc[0].geometry_status, "single_point_source_shape")

    def test_gtfs_times_allow_after_midnight_but_not_invalid_minutes(self):
        self.assertEqual(verify.gtfs_seconds("25:03:02"), 90182)
        for value in ["12:60:00", "-1:00:00", "12:00:60", "no-time"]:
            with self.assertRaises(ValueError):
                verify.gtfs_seconds(value)


if __name__ == "__main__":
    unittest.main()
