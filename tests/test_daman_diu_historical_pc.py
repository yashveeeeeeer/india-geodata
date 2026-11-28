"""Reject missing detached territory, wrong identities and shifted coordinates."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import geopandas as gpd
import pandas as pd
import shapely
from shapely.affinity import translate

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "data/electoral/historical-review/daman-diu-2004"
STEM = "india-pc-daman-diu-2004-research"


class DamanDiuHistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name)
        registry = cls.base / "registry.json"
        registry.write_text(json.dumps({"editions": []}), encoding="utf-8")
        cls.build = cls.base / "build"
        subprocess.run([sys.executable, str(ROOT / "scripts/build-daman-diu-historical-pc.py"),
                        "--existing-registry", str(registry), "--output", str(cls.build)],
                       check=True, capture_output=True, text=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def verify(self, folder):
        return subprocess.run([sys.executable, str(ROOT / "scripts/verify-daman-diu-historical-pc.py"),
                               "--build", str(folder), "--output", str(folder / "review.json")],
                              capture_output=True, text=True)

    def modified(self, name, mutate):
        folder = self.base / name
        shutil.copytree(self.build, folder)
        frame = gpd.read_parquet(folder / (STEM + ".parquet"))
        mutate(frame)
        frame.to_parquet(folder / (STEM + ".parquet"), index=False)
        frame.to_file(folder / (STEM + ".geojson"), driver="GeoJSON")
        return folder

    def test_reviewed_recipe_passes_with_disclosed_point_uncertainty(self):
        result = self.verify(self.build)
        self.assertEqual(result.returncode, 0, result.stderr)
        review = json.loads((self.build / "review.json").read_text(encoding="utf-8"))
        simbor = next(p for p in review["named_location_checks"] if p["code"] == "INDD002")
        self.assertFalse(simbor["covered_by_polygon"])
        self.assertGreater(simbor["distance_metres"], 0)
        self.assertEqual(len(review["components"]), 4)

    def test_missing_simbor_fails_even_with_valid_geometry(self):
        def omit(frame):
            frame.loc[0, "geometry"] = shapely.union_all([
                p for p in shapely.get_parts(frame.geometry.iloc[0])
                if p.centroid.x < 71.1 or p.centroid.x > 72])
        result = self.verify(self.modified("missing-simbor", omit))
        self.assertNotEqual(result.returncode, 0)

    def test_omitted_fort_supplement_fails(self):
        def omit(frame):
            frame.loc[0, "geometry"] = gpd.read_parquet(EVIDENCE / "source-districts.parquet").geometry.union_all()
        self.assertNotEqual(self.verify(self.modified("missing-fort", omit)).returncode, 0)

    def test_crs_label_does_not_hide_coordinate_shift(self):
        def shift(frame):
            frame["geometry"] = frame.geometry.map(lambda geom: translate(geom, yoff=-0.02))
        self.assertNotEqual(self.verify(self.modified("shifted", shift)).returncode, 0)

    def test_wrong_historical_seat_identity_fails(self):
        def wrong(frame):
            frame["pc_no"] = 2
        self.assertNotEqual(self.verify(self.modified("wrong-seat", wrong)).returncode, 0)

    def test_old_download_records_are_preserved(self):
        before = json.loads((EVIDENCE / "baseline-downloads.json").read_text(encoding="utf-8"))
        current = json.loads((ROOT / "docs/nightlights/downloads.json").read_text(encoding="utf-8"))
        self.assertEqual(len(before), 260)
        current_by_url = {r["url"]: r for r in current}
        for row in before:
            self.assertEqual(row, current_by_url[row["url"]])

    def test_only_the_daman_diu_roster_gap_changes(self):
        before = pd.read_csv(EVIDENCE.parent / "goa-2004/current-coverage.csv", keep_default_na=False)
        current = pd.read_csv(EVIDENCE / "current-coverage.csv", keep_default_na=False)
        self.assertEqual(len(current), 543)
        self.assertFalse(current.duplicated(["state_code", "pc_no"]).any())
        self.assertEqual(current.replacement_edition.ne("").sum(), 525)
        pd.testing.assert_frame_equal(before[before.state_code.ne("U04")], current[current.state_code.ne("U04")])
        self.assertEqual(current.loc[current.state_code.eq("U04"), "replacement_edition"].tolist(),
                         ["historical-pc-daman-diu-2004"])


if __name__ == "__main__":
    unittest.main()
