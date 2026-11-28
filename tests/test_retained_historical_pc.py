"""Guard historical identity reuse and publication evidence."""
import importlib.util
import hashlib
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

    def test_jk_followup_adds_only_three_previous_gaps(self):
        directory = ROOT / "data/electoral/historical-review"
        previous = pd.read_csv(directory / "remaining-31/current-coverage.csv", keep_default_na=False)
        current = pd.read_csv(directory / "remaining-24/current-coverage.csv", keep_default_na=False)
        keys = ["state_code", "pc_no"]
        self.assertFalse(current.duplicated(keys).any())
        self.assertEqual(len(current), 543)
        self.assertEqual(current.replacement_edition.ne("").sum(), 522)
        old = previous[previous.replacement_edition.ne("")].set_index(keys)
        pd.testing.assert_frame_equal(old, current.set_index(keys).loc[old.index])
        additions = current[current.replacement_edition.eq("historical-pc-jk-retained-2004")]
        self.assertEqual(set(zip(additions.state_code, additions.pc_no)), {("S09", 2), ("S09", 3), ("S09", 5)})
        assessment = pd.read_csv(directory / "remaining-24/assessment.csv")
        self.assertEqual(len(assessment), 24)
        self.assertEqual(assessment.status.eq("unverified_gap").sum(), 21)

    def test_jk_publication_preserves_existing_downloads_and_evidence(self):
        directory = ROOT / "data/electoral/historical-review/remaining-24"
        baseline = json.loads((directory / "baseline-downloads.json").read_text(encoding="utf-8"))
        current = json.loads((ROOT / "docs/nightlights/downloads.json").read_text(encoding="utf-8"))
        by_url = {item["url"]: item for item in current}
        self.assertEqual(len(baseline), 240)
        for item in baseline:
            self.assertEqual(by_url[item["url"]], item)
        provenance = json.loads((directory / "provenance.json").read_text(encoding="utf-8"))
        for name, key in [("reference-districts.parquet", "reference_subset_sha256"), ("reuse-mapping.csv", "mapping_sha256")]:
            self.assertEqual(hashlib.sha256((directory / name).read_bytes()).hexdigest(), provenance[key])
        report = json.loads((directory / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(report["publication_gate"], "passed")
        self.assertEqual(report["independent_annual_checks"], 345)
        self.assertEqual(report["independent_monthly_and_partial_checks"], 33)
        self.assertEqual(report["geometry_reuses"], 3)
        self.assertTrue(report["approximate_research_geometry"])
        self.assertEqual(report["code_sha256"], hashlib.sha256((ROOT / "scripts/verify-reviewed-pc-reuse.py").read_bytes()).hexdigest())
        build = json.loads((directory / "build.json").read_text(encoding="utf-8"))
        self.assertEqual(build["code_sha256"], hashlib.sha256((ROOT / "scripts/package-reviewed-pc-reuse.py").read_bytes()).hexdigest())
        self.assertEqual(report["build_receipt_sha256"], hashlib.sha256((directory / "build.json").read_bytes()).hexdigest())

    def test_jk_public_assets_match_the_local_build(self):
        directory = ROOT / "data/electoral/historical-review/remaining-24"
        index = json.loads((directory / "public-index.json").read_text(encoding="utf-8"))
        report = json.loads((directory / "public-verification.json").read_text(encoding="utf-8"))
        self.assertEqual(report["files"], 26)
        self.assertTrue(report["all_checks_passed"])
        self.assertEqual(report["index_sha256"], hashlib.sha256((directory / "public-index.json").read_bytes()).hexdigest())
        checked = {row["file"]: row for row in report["checks"]}
        for record in index:
            self.assertEqual(checked[record["file"]]["sha256"], record["sha256"])
            self.assertEqual(checked[record["file"]]["bytes"], record["bytes"])
            self.assertFalse(checked[record["file"]]["credentials_used"])
        receipt = json.loads((directory / "public-report-receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["sha256"], hashlib.sha256((directory / "public-verification.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
