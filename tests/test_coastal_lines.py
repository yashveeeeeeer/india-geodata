from pathlib import Path
import tempfile
import unittest

from shapely.geometry import LineString, MultiLineString, Point

from scripts.clean_coastal_lines import LAYERS, build, retain


class CoastalLinesTest(unittest.TestCase):
    def test_omit_only_collapsed_lines(self):
        collapsed = [(72, 18), (72, 18)]
        self.assertFalse(retain(LineString(collapsed)))
        self.assertFalse(retain(MultiLineString([collapsed])))
        self.assertTrue(retain(LineString([*collapsed, (73, 19), (72, 18)])))
        mixed = MultiLineString([collapsed, [(71, 19), (72, 18)]])
        for feature in (None, Point(72, 18), LineString(), mixed):
            with self.subTest(feature=feature), self.assertRaises(ValueError):
                retain(feature)

    def test_changed_source_is_rejected_before_reading_offsets(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = folder / next(iter(LAYERS))
            source.write_bytes(b"unknown version")
            with self.assertRaisesRegex(ValueError, "Source file has changed"):
                build(source, folder)
            self.assertEqual(list(folder.iterdir()), [source])
