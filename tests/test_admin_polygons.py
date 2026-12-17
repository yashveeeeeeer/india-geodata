"""Regressions for the pinned administrative polygon repairs."""

import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

from shapely import LineString, MultiPolygon, Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from admin_polygon_edges import verify_edges
from clean_admin_polygons import REGISTRY, build, registry, repair, transform


class AdministrativePolygons(unittest.TestCase):
    def test_crossing_must_be_an_intersection_of_original_edges(self):
        folded = Polygon([(0, 0), (3, 2), (0, 2), (2, 0)])
        fixed = repair(folded)
        self.assertTrue(fixed.is_valid)
        self.assertEqual(len(fixed.geoms), 2)
        self.assertEqual(verify_edges(folded, fixed), 1)
        self.assertTrue(fixed.boundary.covers(Point(1.2, 0.8)))
        with self.assertRaises(ValueError):
            verify_edges(folded, folded.buffer(0))

    def test_retraced_spike_and_collapsed_part(self):
        spike = Polygon([(0, 0), (0, 2), (1, 2), (1, 3), (1, 2), (2, 2), (2, 0)])
        collapsed = Polygon([(4, 4), (4, 4), (4, 4)])
        self.assertTrue(repair(MultiPolygon([spike, collapsed])).equals(box(0, 0, 2, 2)))
        for obj in (collapsed, Polygon(), None, LineString([(0, 0), (0, 1)])):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                repair(obj)

    def test_ring_touch_preserves_hole_and_unchanged_neighbour(self):
        original = Polygon([(0, 0), (5, 0), (5, 5), (0, 5), (0, 2),
                            (2, 3), (2, 1), (0, 2), (0, 0)])
        result = repair(original)
        self.assertEqual(result.area, 23)
        self.assertFalse(result.covers(Point(1, 2)))
        self.assertIs(repair(result), result)
        with self.assertRaises(ValueError):
            verify_edges(original, box(0, 0, 5, 5))
        with self.assertRaises(ValueError):
            verify_edges(result, Polygon([(0, 0), (5, 0), (5, 5), (0, 5.000001)]))

    def test_input_and_existing_files_are_protected(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            p = folder / "example.parquet"
            p.write_bytes(b"different version")
            with self.assertRaisesRegex(ValueError, "source bytes"):
                transform(p, {"raw_sha256": hashlib.sha256(b"pinned").hexdigest()})
            target = folder / "cleaned-example.parquet"
            target.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                build(p, folder, {})
            self.assertEqual(target.read_bytes(), b"keep")

    def test_source_rows_and_hashes(self):
        layers = registry()
        with (REGISTRY / "changes.csv").open(encoding="utf-8", newline="") as stream:
            changes = list(csv.DictReader(stream))
        self.assertEqual({r["file"] for r in changes}, set(layers))
        for name, layer in layers.items():
            group = [r for r in changes if r["file"] == name]
            with self.subTest(file=name):
                self.assertEqual(len(group), int(layer["repaired"]))
                self.assertEqual(len(group), len({r["source_row"] for r in group}))
                self.assertNotEqual(layer["raw_sha256"], layer["cleaned_sha256"])
                for r in group:
                    self.assertTrue(1 <= int(r["source_row"]) <= int(layer["rows"]))
                    self.assertNotEqual(r["before_wkb_sha256"], r["after_wkb_sha256"])
                    self.assertLess(abs(float(r["area_delta_m2"])), 5.0)
        self.assertEqual(int(layers["SOI_States.parquet"]["repaired"]), 11)
        self.assertEqual(int(layers["SOI_Districts.parquet"]["repaired"]), 70)
