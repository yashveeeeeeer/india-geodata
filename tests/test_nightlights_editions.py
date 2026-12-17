"""Small counterexamples for the boundary and partial-year calculation rules."""

import importlib.util
import json
from pathlib import Path
import sys
import unittest

import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio import Affine
from shapely.geometry import box, Polygon, MultiPolygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from constituency_data import polygon_indices, zonal


def module(filename):
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_"), ROOT / "scripts" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


prepare = module("prepare-nightlights-editions.py").prepare
repair = module("prepare-nightlights-editions.py").repair_area
weighted = module("build-viirs-partial-year.py").weighted_partial
require_table = module("package-nightlights-editions.py").require_table


class EditionMethods(unittest.TestCase):
    def test_nonempty_download_sizes(self):
        size = module("sync-nightlights-extension.py").download_size
        self.assertEqual(size(999), "999 B")
        self.assertEqual(size(34_472), "34.5 KB")
        self.assertEqual(size(50_000), "0.1 MB")
        self.assertEqual(size(7_582_311), "7.6 MB")
        folder = ROOT / "data/remote-sensing/nightlights-boundaries"
        records = json.loads((ROOT / "docs/nightlights/downloads.json").read_bytes())
        labels = {r["file"]: size(r["bytes"]) for r in records}
        source = json.loads((folder / "metadata.json").read_bytes())
        for file in source["files"]:
            self.assertEqual(file["size"], labels[file["filename"]], file["filename"])

    def test_overlapping_fragments_count_pixels_once_per_seat(self):
        frame = gpd.GeoDataFrame({"state": ["S", "S"], "seat": [1, 1], "name": ["Alpha", "Alpha"],
                                  "geometry": [box(0, 0, 2, 2), box(1, 0, 3, 2)]}, crs=4326)
        prepared, lineage = prepare(frame, {"id": "test", "region": "S"}, ["state", "seat"], "name", "state")
        self.assertEqual(len(prepared), 1)
        self.assertEqual(len(lineage), 2)
        idx = polygon_indices(prepared, (2, 3), Affine(1, 0, 0, 0, -1, 2))
        result = zonal(np.ones((2, 3)), idx)
        self.assertEqual(result["sum"].iloc[0], 6)

    def test_display_zero_and_sangha_are_not_ordinary_seats(self):
        frame = gpd.GeoDataFrame({"state": [None, "S", "S", "S"], "seat": [999, 0, 32, 1],
                                  "name": ["Display", "", "Sangha", "Alpha"],
                                  "is_constituency": [False, True, True, True],
                                  "geometry": [box(i, 0, i+1, 1) for i in range(4)]}, crs=4326)
        prepared, _ = prepare(frame, {"id": "test", "region": "S"}, ["state", "seat"], "name", "state")
        self.assertEqual((prepared.status == "computed").sum(), 1)
        idx = polygon_indices(prepared, (1, 4), Affine(1, 0, 0, 0, -1, 1))
        result = zonal(np.ones((1, 4)), idx)
        self.assertEqual(result["sum"].notna().sum(), 1)

    def test_conflicting_repeated_seat_keys_fail(self):
        frame = gpd.GeoDataFrame({"state": ["S", "S"], "seat": [1, 1], "name": ["Alpha", "Beta"],
                                  "geometry": [box(0, 0, 1, 1), box(1, 0, 2, 1)]}, crs=4326)
        with self.assertRaises(AssertionError):
            prepare(frame, {"id": "test", "region": "S"}, ["state", "seat"], "name", "state")

    def test_collapsed_polygon_does_not_break_valid_island(self):
        geometry = MultiPolygon([box(0, 0, 1, 1), Polygon([(2, 2), (2, 2), (2, 2), (2, 2)])])
        result = repair(geometry)
        self.assertTrue(result.is_valid)
        self.assertEqual(result.area, 1)

    def test_partial_year_weights_observations_and_preserves_negative_radiance(self):
        light = np.array([[2., -3., 100., -9999.], [10., -1., 200., 99.]])
        counts = np.array([[1., 1., 0., 4.], [3., 1., 0., 0.]])
        result = weighted(light, counts)
        np.testing.assert_allclose(result, [8., -2., np.nan, np.nan], equal_nan=True)
        self.assertNotEqual(result[0], light[:, 0].mean())

    def test_publication_gate_rejects_excluded_values_and_inconsistent_counts(self):
        good = pd.DataFrame({"region_id": ["A"], "year": [2026], "status": ["computed"],
                             "grid_pixels": [3], "valid_pixels": [2], "sum": [-4.], "mean": [-2.], "max": [-1.]})
        require_table(good.copy(), ["region_id", "year"], ["A"])
        for field, value in (("status", "excluded_display_area"), ("valid_pixels", 4), ("sum", 15.)):
            broken = good.copy()
            broken[field] = value
            with self.assertRaises(AssertionError):
                require_table(broken, ["region_id", "year"], ["A"])


if __name__ == "__main__":
    unittest.main()
