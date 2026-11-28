"""Geometric and numerical invariants, including overlap and missing input."""

import importlib.util
from pathlib import Path
import sys
import unittest

import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.transform import from_origin
from shapely.geometry import box, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from constituency_data import polygon_indices, zonal, independent_pixel_check, polygonal

spec = importlib.util.spec_from_file_location("crosswalk", Path(__file__).resolve().parents[1] / "scripts/district-to-ac.py")
crosswalk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crosswalk)


def frame(ids, geometries):
    return gpd.GeoDataFrame({"region_id": ids, "source_id": ids, "region_name": ids,
                            "state_name": "test", "boundary_edition": "test", "status": "computed",
                            "geometry": geometries}, crs=6933)


class CrosswalkTests(unittest.TestCase):
    def test_cross_state_intersections_and_unassigned_source_are_not_allocated(self):
        districts = frame(["1", "0"], [box(0,0,10,10), box(10,0,20,10)])
        acs = frame(["a", "b"], [box(0,0,10,10), box(10,0,20,10)])
        acs.loc[0, "state_name"] = "different state"
        weights, coverage, _ = crosswalk.build_crosswalk(districts, acs)
        self.assertEqual(len(weights), 0)
        self.assertTrue((coverage.residual_share == 1).all())
        self.assertEqual(coverage.cross_state_share.iloc[0], 1)
        self.assertEqual(coverage.excluded_source_share.iloc[1], 1)

    def test_missing_and_ambiguous_land_are_not_redistributed(self):
        districts = frame(["1"], [box(0, 0, 10, 10)])
        acs = frame(["a", "b"], [box(0, 0, 6, 10), box(4, 0, 8, 10)])
        weights, coverage, audit = crosswalk.build_crosswalk(districts, acs)
        self.assertAlmostEqual(weights.set_index("ac_id").area_weight["a"], .4)
        self.assertAlmostEqual(weights.set_index("ac_id").area_weight["b"], .2)
        self.assertAlmostEqual(coverage.ambiguous_share.iloc[0], .2)
        self.assertAlmostEqual(coverage.uncovered_share.iloc[0], .2)
        values = pd.DataFrame({"district_id": ["1"], "total": [100]})
        estimates, residual, audit = crosswalk.allocate(values, weights, coverage, "total")
        self.assertAlmostEqual(estimates.estimate.sum(), 60)
        self.assertAlmostEqual(residual.unallocated_value.sum(), 40)
        self.assertAlmostEqual(audit["conservation_error"], 0)

    def test_partial_inputs_do_not_become_complete_estimates(self):
        districts = frame(["1", "2"], [box(0, 0, 5, 10), box(5, 0, 10, 10)])
        acs = frame(["a"], [box(0, 0, 10, 10)])
        weights, coverage, _ = crosswalk.build_crosswalk(districts, acs)
        values = pd.DataFrame({"district_id": ["1"], "total": [100]})
        result, _, _ = crosswalk.allocate(values, weights, coverage, "total")
        self.assertTrue(pd.isna(result.estimate.iloc[0]))
        self.assertFalse(result.input_complete.iloc[0])
        with self.assertRaises(ValueError):
            crosswalk.allocate(pd.concat([values, values]), weights, coverage, "total")
        with self.assertRaises(ValueError):
            crosswalk.allocate(values.assign(total=np.nan), weights, coverage, "total")


class PixelTests(unittest.TestCase):
    def test_holes_zeros_missing_and_independent_membership(self):
        geom = Polygon([(0,0), (4,0), (4,4), (0,4)], holes=[[(1,1), (3,1), (3,3), (1,3)]])
        regions = frame(["a", "b"], [geom, box(8, 8, 9, 9)])
        transform = from_origin(0, 4, 1, 1)
        values = np.arange(16, dtype=float).reshape(4, 4)
        valid = np.ones((4, 4), dtype=bool)
        valid[0, 1] = False
        idx = polygon_indices(regions, values.shape, transform)
        result = zonal(values, idx, valid, threshold=7)
        self.assertEqual(result.valid_pixels.iloc[0], 11)
        self.assertEqual(result.grid_pixels.iloc[0], 12)
        self.assertEqual(result["sum"].iloc[0], 89)
        self.assertTrue(pd.isna(result["sum"].iloc[1]))
        checks = independent_pixel_check(values, valid, regions, idx, transform, [0])
        self.assertEqual(checks[0]["unexplained_differences"], 0)

    def test_invalid_polygon_repair_preserves_polygonal_parts(self):
        bowtie = Polygon([(0,0), (2,2), (0,2), (2,0), (0,0)])
        fixed = polygonal(bowtie)
        self.assertTrue(fixed.is_valid)
        self.assertEqual(fixed.area, 2)


if __name__ == "__main__":
    unittest.main()
