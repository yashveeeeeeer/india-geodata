"""Regression cases for metric-only GeoJSON roundtrip diagnostics."""
import importlib.util
from pathlib import Path
import sys
import unittest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('research_package', ROOT/'scripts/package-public-research-nightlights.py')
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class ProjectedRoundtrip(unittest.TestCase):
    def test_valid_identity_needs_no_cleanup(self):
        geometry = box(0, 0, 100, 100)
        differences, checks = package.projected_roundtrip_diagnostics([geometry], [geometry])
        self.assertEqual(differences, [0.0])
        for side in ['original', 'readback']:
            self.assertTrue(checks[0][side]['valid_before'])
            self.assertEqual(checks[0][side]['diagnostic_cleanup_area_delta_m2'], 0.0)

    def test_microscopic_self_touch_is_diagnostic_only(self):
        geometry = Polygon([(0, 0), (.001, .001), (0, .001), (.001, 0), (0, 0)])
        original_bytes = geometry.wkb
        self.assertFalse(geometry.is_valid)
        differences, checks = package.projected_roundtrip_diagnostics([geometry], [geometry])
        self.assertEqual(differences, [0.0])
        self.assertFalse(checks[0]['original']['valid_before'])
        self.assertAlmostEqual(checks[0]['original']['diagnostic_cleanup_area_delta_m2'], .0000005)
        self.assertEqual(geometry.wkb, original_bytes)
        self.assertFalse(geometry.is_valid)

    def test_material_cleanup_is_rejected(self):
        geometry = Polygon([(0, 0), (1, 1), (0, 1), (1, 0), (0, 0)])
        with self.assertRaisesRegex(ValueError, 'cleanup exceeds tolerance'):
            package.projected_roundtrip_diagnostics([geometry], [geometry])

    def test_material_roundtrip_change_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'area difference exceeds tolerance'):
            package.projected_roundtrip_diagnostics([box(0, 0, 1, 1)], [box(.1, 0, 1.1, 1)])

    def test_identical_metric_copies_need_no_repair_after_geographic_identity_check(self):
        geometry = Polygon([(0, 0), (1, 1), (0, 1), (1, 0), (0, 0)])
        before = geometry.wkb
        differences, checks = package.projected_roundtrip_diagnostics(
            [geometry], [geometry], geographic_identity_verified=True)
        self.assertEqual(differences, [0.0])
        self.assertEqual(checks[0]['comparison_basis'], 'identical_valid_geographic_coordinates')
        self.assertFalse(checks[0]['original']['diagnostic_cleanup_applied'])
        self.assertEqual(geometry.wkb, before)

    def test_geographic_identity_flag_cannot_hide_different_metric_coordinates(self):
        with self.assertRaisesRegex(ValueError, 'area difference exceeds tolerance'):
            package.projected_roundtrip_diagnostics(
                [box(0, 0, 1, 1)], [box(.1, 0, 1.1, 1)], geographic_identity_verified=True)


if __name__ == '__main__': unittest.main()
