"""Regression cases for nullable polygon editions and the publication ledger."""

from collections import Counter
import csv
from pathlib import Path
import sys
import unittest

from shapely import Polygon, box, MultiPolygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from admin_polygon_edges import verify_edges
from rural_polygons import REGISTER, decimal_pair, decide, registry
from verify_rural_polygons import check_change


class RuralPolygons(unittest.TestCase):
    def test_keep_valid_and_flag_collapse(self):
        valid = box(81.15, 22.41, 81.16, 22.42)
        self.assertIs(decide(valid)[0], valid)
        collapsed = Polygon([(81.154767, 22.4167296), (81.1547783, 22.4165877),
                             (81.154767, 22.4167296), (81.154767, 22.4167296)])
        self.assertEqual(decide(collapsed), (None, "withheld_collapsed"))
        repaired, status = decide(MultiPolygon([valid, collapsed]))
        self.assertTrue(repaired.equals(valid))
        self.assertEqual(status, "repaired")
        with self.assertRaises(ValueError):
            check_change(valid, None, "withheld_collapsed")

    def test_keep_zero_third_coordinate(self):
        import shapely as sh
        ring = Polygon([(76, 20, 0), (76, 20.01, 0), (76.01, 20.01, 0),
                        (76.01, 20.02, 0), (76.01, 20.01, 0), (76.01, 20, 0)])
        repaired, status = decide(ring)
        self.assertEqual(status, "repaired")
        self.assertTrue(repaired.has_z)
        self.assertTrue((sh.get_coordinates(repaired, include_z=True)[:, 2] == 0).all())
        self.assertEqual(sh.to_wkb(repaired, flavor="iso")[1:5], (1003).to_bytes(4, "little"))

    def test_bicharpur_decimal_junction(self):
        a = (80.6132277, 20.7257421)
        b = (80.6132373, 20.7258212)
        c = (80.6132469, 20.7259003)
        # The crossing point already belongs to the neighbouring ring.
        other = Polygon([b, (80.612, 20.726), (80.612, 20.725)])
        before = MultiPolygon([Polygon([a, c, (80.614, 20.7258)]), other])
        after = MultiPolygon([Polygon([a, b, c, (80.614, 20.7258)]), other])
        self.assertEqual(verify_edges(before, after, convert=decimal_pair,
                                      include_source_vertices=True), 0)
        different = Polygon([a, (80.6132374, b[1]), c, (80.614, 20.7258)])
        with self.assertRaises(ValueError):
            verify_edges(before, MultiPolygon([different, other]), convert=decimal_pair,
                         include_source_vertices=True)

    def test_no_inferred_footprints(self):
        # Odd-edge fill and a union disagree on the overlapping faces.
        overlap = MultiPolygon([box(70, 21, 71, 22), box(70.5, 21.5, 71.5, 22.5)])
        self.assertEqual(decide(overlap), (None, "withheld_disagreement"))
        folded = Polygon([(76, 20), (77, 21), (76, 21), (77, 20)])
        self.assertEqual(decide(folded), (None, "withheld_area"))
        with self.assertRaises(ValueError):
            check_change(folded, folded.buffer(0), "repaired")

    def test_all_rows_reconcile(self):
        with (REGISTER / "changes.csv").open(encoding="utf-8", newline="") as stream:
            log = list(csv.DictReader(stream))
        specs = registry()
        self.assertEqual(len(specs), 8)
        self.assertEqual({r["file"] for r in log}, set(specs))
        self.assertEqual(len({(r["file"], r["source_row"]) for r in log}), len(log))
        for key, spec in specs.items():
            group = [r for r in log if r["file"] == key]
            checks = Counter()
            for r in group:
                self.assertTrue(0 < int(r["source_row"]) <= int(spec["rows"]))
                repaired = r["status"].startswith("repaired")
                checks["repaired" if repaired else "withheld"] += 1
                self.assertEqual(bool(r["cleaned_wkb_sha256"]), repaired)
                self.assertNotEqual(r["original_wkb_sha256"], r["cleaned_wkb_sha256"])
                self.assertEqual(int(r["parts_after"]) > 0, repaired)
            self.assertEqual(len(group), int(spec["invalid"]))
            for kind in ("repaired", "withheld"):
                self.assertEqual(checks[kind], int(spec[kind]))
        village = {int(r["source_row"]): r["status"] for r in log
                   if r["file"] == "SOI_villages.parquet"}
        self.assertEqual(village[316360], "repaired_decimal")
        self.assertEqual(village[307025], "withheld_collapsed")
        self.assertEqual(village[529886], "withheld_collapsed")
        self.assertEqual(village[257745], "withheld_area")
