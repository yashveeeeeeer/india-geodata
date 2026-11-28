"""Guard historical identity reuse and publication evidence."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("retained", ROOT / "scripts/build-retained-historical-pc.py")
retained = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retained)


class RetainedHistoricalTests(unittest.TestCase):
    def test_reuse_preserves_zero_missing_negative_and_source_flags(self):
        source = pd.DataFrame({"region_id":["old:1"]*3, "boundary_edition":["source"]*3,
                               "year":[2024,2025,2026], "sum":[0.,None,-3.],
                               "source_status":["native","native","partial"]})
        mapping = pd.DataFrame({"reused_from_region_id":["old:1"], "region_id":["historical:1"]})
        result = retained.subset(source, mapping)
        pd.testing.assert_series_equal(source["sum"], result["sum"])
        self.assertEqual(result.source_status.tolist(), source.source_status.tolist())
        self.assertEqual(result.verified_election_year.unique().tolist(), [2004])
        self.assertEqual(result.geometry_source_reference_year.unique().tolist(), [2019])

    def test_missing_or_duplicate_reuse_identity_fails(self):
        source = pd.DataFrame({"region_id":["A"], "boundary_edition":["source"]})
        for ids in (["A","A"], ["A","B"]):
            mapping = pd.DataFrame({"reused_from_region_id":ids, "region_id":["new:1","new:2"]})
            with self.assertRaises(ValueError): retained.subset(source, mapping)

    def test_followup_does_not_double_count_baseline_reconstructions(self):
        directory = ROOT / "data/electoral/historical-review"
        baseline = pd.read_csv(directory / "pc-reconstruction-gaps.csv")
        assessment = pd.read_csv(directory / "remaining-31/assessment.csv")
        mapping = pd.read_csv(directory / "remaining-31/reuse-mapping.csv")
        self.assertEqual(set(zip(baseline.state_code, baseline.pc_no)), set(zip(assessment.state_code, assessment.pc_no)))
        passed = assessment[assessment.status.eq("verified_retained_research_geometry")]
        self.assertEqual(set(zip(passed.state_code, passed.pc_no)), set(zip(mapping.historical_state_code, mapping.historical_pc_no)))
        self.assertEqual(len(passed), 7)
        self.assertEqual(len(assessment)-len(passed), 24)
        self.assertEqual(len(pd.read_csv(directory / "remaining-31/current-coverage.csv")), 543)
        report = json.loads((directory / "remaining-31/retained-verification.json").read_text(encoding="utf-8"))
        self.assertEqual(report["publication_gate"], "passed")
        self.assertEqual(report["independent_annual_checks"], 805)
        self.assertEqual(report["independent_monthly_and_partial_checks"], 77)
        self.assertTrue(report["approximate_research_geometry"])


if __name__ == "__main__":
    unittest.main()
