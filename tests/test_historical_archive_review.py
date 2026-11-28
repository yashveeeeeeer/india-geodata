"""Regression checks for the published historical coverage claims."""

import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/electoral/historical-review"


def rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class HistoricalCoverageTests(unittest.TestCase):
    def test_same_identities_do_not_claim_exact_geometry(self):
        ac = rows("ac-identity-coverage.csv")
        pc = rows("pc-identity-coverage.csv")
        self.assertEqual(len(ac), 4109)
        self.assertEqual(len({(r["ST_CODE"], r["AC_NO"]) for r in ac}), 4109)
        self.assertEqual(len(pc), 543)
        self.assertEqual(len({(r["state_code"], r["pc_no"]) for r in pc}), 543)
        matched = [r for r in pc if r["replacement_edition"]]
        self.assertEqual(len(matched), 512)
        self.assertEqual({r["coverage_status"] for r in matched}, {"same_seat_reconstructed_approximate"})
        self.assertEqual(sum(r["replacement_edition"] == "pre2008-pc-reconstructed" for r in matched), 338)
        self.assertEqual(sum(r["replacement_edition"] == "post2000-pc-reconstructed" for r in matched), 174)
        self.assertFalse(any("pre2000-pc" in r["replacement_edition"] for r in pc))

    def test_gaps_and_original_validity_are_explicit(self):
        gaps = rows("pc-reconstruction-gaps.csv")
        self.assertEqual(len(gaps), 31)
        self.assertEqual({r["state_code"] for r in gaps},
                         {"S02", "S05", "S09", "S16", "S17", "S21", "S28", "U01", "U02", "U03", "U04", "U05", "U06", "U07"})
        self.assertEqual(sum(r["original_geometry_valid"] == "False" for r in rows("pc-identity-coverage.csv")), 9)
        audit = json.loads((DATA / "audit.json").read_text())
        self.assertEqual(audit["pre2000_up_missing_pc_numbers"], [1, 2, 3, 4, 85])
        self.assertEqual(audit["corrected_ac_jk_missing_numbers_relative_to_87_seat_roster"], [74, *range(78, 88)])

    def test_inputs_and_report_tables_have_not_changed(self):
        audit = json.loads((DATA / "audit.json").read_text())
        for name, checksum in audit["original_component_hashes"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), checksum, name)
        for name, info in audit["files"].items():
            self.assertEqual(hashlib.sha256((DATA / name).read_bytes()).hexdigest(), info["sha256"], name)
        self.assertEqual(sum(int(r["source_invalid_geometries"]) for r in rows("reorganisation-topology.csv")), 0)
        self.assertLess(max(float(r["overlap_share"]) for r in rows("reorganisation-topology.csv")), 1e-10)


if __name__ == "__main__":
    unittest.main()
