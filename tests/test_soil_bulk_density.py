"""Offline checks for coordinate order, masking, scaling, and native grid subsets."""
import importlib.util
import math
import csv
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.io import MemoryFile

spec = importlib.util.spec_from_file_location("soil_bulk_density", Path(__file__).parents[1] / "scripts/soil_bulk_density.py")
soil = importlib.util.module_from_spec(spec)
spec.loader.exec_module(soil)


class SoilBulkDensityTests(unittest.TestCase):
    def test_masked_is_missing_and_zero_is_not_reinterpreted(self):
        self.assertEqual(soil.raw_and_scaled(np.ma.masked), (None, None))
        self.assertEqual(soil.raw_and_scaled(142), (142, 1.42))
        self.assertEqual(soil.raw_and_scaled(0), (0, 0.0))

    def test_known_coordinate_order_and_round_trip(self):
        x, y = soil.TO_NATIVE.transform(77, 28)
        # Analytic sinusoidal branch of the northern IGH lobe, central meridian 30E.
        radius = 6378137
        self.assertAlmostEqual(x, radius * (math.radians(47) * math.cos(math.radians(28)) + math.radians(30)), places=3)
        self.assertAlmostEqual(y, radius * math.radians(28), places=3)
        lon, lat = soil.TO_WGS84.transform(x, y)
        self.assertAlmostEqual(lon, 77, places=9)
        self.assertAlmostEqual(lat, 28, places=9)

    def test_named_csv_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "points.csv"
            path.write_text("latitude,id,longitude\n28,example,77\n", encoding="utf-8")
            point = soil.read_points(path)[0]
            self.assertEqual((point["longitude"], point["latitude"]), (77, 28))
            path.write_text("longitude,latitude\nnan,28\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                soil.read_points(path)

    def test_bbox_native_alignment_and_contains_edges(self):
        transform = Affine(250, 0, -19949000, 0, -250, 8361000)
        bbox = (76.95, 27.95, 77.05, 28.05)
        window = soil.bbox_window(bbox, transform)
        for lon, lat in ((bbox[0], bbox[1]), (bbox[2], bbox[3])):
            x, y = soil.TO_NATIVE.transform(lon, lat)
            col, row = ~transform * (x, y)
            self.assertLessEqual(window.col_off, col)
            self.assertLessEqual(window.row_off, row)
            self.assertGreaterEqual(window.col_off + window.width, col)
            self.assertGreaterEqual(window.row_off + window.height, row)

    def test_published_csv_depths_uncertainty_and_masks(self):
        directory = Path(__file__).parents[1] / "data/environment/soil-bulk-density"
        with (directory / "india-example-bulk-density.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 120)
        for depth in soil.DEPTHS:
            selected = [r for r in rows if r["depth_cm"] == depth.removesuffix("cm")]
            self.assertEqual(len(selected), 20)
            for identity in {r["id"] for r in selected}:
                group = {r["statistic"]: r for r in selected if r["id"] == identity}
                self.assertEqual(set(group), set(soil.STATS))
                for row in group.values():
                    if identity in ("masked-land-example", "ocean-nodata-check"):
                        self.assertEqual((row["status"], row["bdod_cg_cm3"], row["bulk_density_g_cm3"]), ("nodata", "", ""))
                    else:
                        self.assertEqual(float(row["bulk_density_g_cm3"]), int(row["bdod_cg_cm3"]) / 100)
                if group["median"]["status"] == "ok":
                    self.assertLessEqual(int(group["q05"]["bdod_cg_cm3"]), int(group["median"]["bdod_cg_cm3"]))
                    self.assertLessEqual(int(group["median"]["bdod_cg_cm3"]), int(group["q95"]["bdod_cg_cm3"]))

    def test_shipped_rasters_match_coordinate_values(self):
        directory = Path(__file__).parents[1] / "data/environment/soil-bulk-density"
        with (directory / "india-example-bulk-density.csv").open(newline="", encoding="utf-8") as stream:
            expected = {r["source_layer"]: int(r["bdod_cg_cm3"]) for r in csv.DictReader(stream) if r["id"] == "north-india-example"}
        for depth in soil.DEPTHS:
            with zipfile.ZipFile(directory / f"rasters-{depth}.zip") as archive:
                self.assertIsNone(archive.testzip())
                tiffs = [n for n in archive.namelist() if n.endswith(".tif")]
                self.assertEqual(len(tiffs), 4)
                for name in tiffs:
                    with MemoryFile(archive.read(name)) as memory, memory.open() as dataset:
                        self.assertEqual(dataset.res, (250, 250))
                        self.assertEqual(dataset.nodata, -32768)
                        self.assertEqual(dataset.dtypes, ("int16",))
                        self.assertFalse(dataset.crs.is_geographic)
                        value = next(dataset.sample([soil.TO_NATIVE.transform(77, 28)]))[0]
                        self.assertEqual(value, expected[Path(name).stem])

    def test_published_download_checksums(self):
        directory = Path(__file__).parents[1] / "data/environment/soil-bulk-density"
        manifest = json.loads((directory / "integrity.json").read_text(encoding="utf-8"))
        for record in manifest["files"]:
            path = directory / record["file"]
            self.assertEqual(path.stat().st_size, record["bytes"])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), record["sha256"])


if __name__ == "__main__":
    unittest.main()
