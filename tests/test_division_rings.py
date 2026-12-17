"""Preserve source arcs, properties and the original division files."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from shapely import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from division_rings import DIVISIONS, FILES, build, check_grid, decode, encode, faces, neighbors


class DivisionRings(unittest.TestCase):
    def test_crossing_has_two_lobes(self):
        source = Polygon([(0, 0), (3, 3), (0, 3), (3, 0), (0, 0)])
        rebuilt = faces(source)
        self.assertTrue(rebuilt.is_valid)
        self.assertEqual(len(rebuilt.geoms), 2)
        self.assertEqual(rebuilt.area, 4.5)
        self.assertEqual(check_grid(source, rebuilt), 1)
        with self.assertRaisesRegex(ValueError, "boundary mismatch"):
            check_grid(source, rebuilt.geoms[0])
        with self.assertRaisesRegex(ValueError, "Unsupported crossing"):
            check_grid(source, Polygon([(0, 0), (1, 1.5), (3, 0), (0, 0)]))

    def test_retraced_edge_is_private(self):
        source = Polygon([(0, 0), (3, 0), (3, 3), (2, 3), (2, 4), (2, 3), (0, 3), (0, 0)])
        doc = {"objects": {"map": {"geometries": [{}]}},
               "transform": {"scale": [1, 1], "translate": [0, 0]}}
        self.assertFalse(neighbors(encode(doc, [source])))
        clean = faces(source)
        self.assertEqual(clean.area, 9)
        self.assertEqual(check_grid(source, clean), 0)

    def test_refuse_changed_source_and_existing_target(self):
        with TemporaryDirectory() as folder:
            path = DIVISIONS / "haryana.topo.json"
            fake = Path(folder) / path.name
            fake.write_bytes(path.read_bytes() + b" ")
            target = Path(folder) / "existing.topo.json"
            target.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError, "Source hash"):
                build(fake, target)
            with self.assertRaises(FileExistsError):
                build(path, target)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_rebuild_and_read_back_all_divisions(self):
        rows = changed = adjacent = 0
        with TemporaryDirectory() as folder:
            for key in FILES:
                source = DIVISIONS / (key + ".topo.json")
                target = Path(folder) / ("cleaned-" + source.name)
                before = source.read_bytes()
                changed += len(build(source, target))
                self.assertEqual(before, source.read_bytes())
                self.assertTrue(target.read_bytes() == (DIVISIONS / target.name).read_bytes())
                doc = json.loads(target.read_bytes())
                rows += len(decode(doc))
                adjacent += len(neighbors(doc))
        self.assertEqual((rows, changed, adjacent), (28, 8, 37))


if __name__ == "__main__":
    unittest.main()
