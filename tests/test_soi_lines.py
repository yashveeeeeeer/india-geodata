"""Regression checks for the Survey of India line extracts."""

from pathlib import Path
import sys
import tempfile
import unittest

from shapely import LineString, MultiLineString, Point

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from clean_soi_lines import build, checked_line


class TransportLines(unittest.TestCase):
    def test_ordinary_line_is_unchanged(self):
        loop = LineString([(77, 28), (78, 29), (77, 28)])
        self.assertIs(checked_line(loop), loop)

    def test_metro_4_and_5_have_no_line(self):
        point = (75.7725442, 26.9020283)
        self.assertIsNone(checked_line(LineString([point, point])))

    def test_multipart_retains_vertex_order_and_extent(self):
        first = [(80, 28), (81, 29)]
        second = [(79, 30), (80, 31)]
        collapsed = [(78, 26), (78, 26)]
        source = MultiLineString([first, collapsed, second])
        result = checked_line(source)
        self.assertTrue(result.is_valid)
        self.assertEqual([list(part.coords) for part in result.geoms], [first, second])
        self.assertEqual(result.bounds, (79, 28, 81, 31))
        self.assertEqual(len(source.geoms), 3)

    def test_single_surviving_component(self):
        route = [(78, 31), (79, 31)]
        source = MultiLineString([[(78, 31)] * 2, route])
        self.assertEqual(list(checked_line(source).geoms[0].coords), route)

    def test_unexpected_input_stops_build(self):
        for geometry in [None, LineString(), Point(77, 28)]:
            with self.assertRaises(ValueError):
                checked_line(geometry)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "SOI_Metros.parquet"
            source.write_bytes(b"unreviewed")
            with self.assertRaisesRegex(ValueError, "Unreviewed source"):
                build(source, Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [source])


if __name__ == "__main__":
    unittest.main()
