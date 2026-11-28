"""Reject historical label swaps, lost islands and shifted Goa geometry."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import geopandas as gpd
import pandas as pd
from shapely.affinity import translate

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "data/electoral/historical-review/goa-2004"


class GoaHistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name)
        registry = cls.base / "registry.json"
        registry.write_text(json.dumps({"editions": []}), encoding="utf-8")
        cls.build = cls.base / "build"
        subprocess.run([sys.executable, str(ROOT / "scripts/build-goa-historical-pc.py"),
                        "--existing-registry", str(registry), "--output", str(cls.build)],
                       check=True, capture_output=True, text=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def verify(self, folder):
        return subprocess.run([sys.executable, str(ROOT / "scripts/verify-goa-historical-pc.py"),
                               "--build", str(folder), "--output", str(folder / "review.json")],
                              capture_output=True, text=True)

    def modified(self, name, mutate):
        folder = self.base / name
        shutil.copytree(self.build, folder)
        frame = gpd.read_parquet(folder / "india-pc-goa-2004-research.parquet")
        mutate(frame)
        frame.to_parquet(folder / "india-pc-goa-2004-research.parquet", index=False)
        frame.to_file(folder / "india-pc-goa-2004-research.geojson", driver="GeoJSON")
        return folder

    def test_reviewed_recipe_passes(self):
        result = self.verify(self.build)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_swapped_names_fail_even_with_valid_geometry(self):
        def swap(frame):
            frame["pc_name"] = frame.pc_name.iloc[::-1].to_list()
        result = self.verify(self.modified("swapped", swap))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AssertionError", result.stderr)

    def test_omitted_pequene_fails(self):
        def omit(frame):
            islands = gpd.read_parquet(EVIDENCE / "source-offshore.parquet")
            pequene = islands.loc[islands.objectid.eq(9644), "geometry"].iloc[0]
            i = frame.index[frame.pc_no.eq(2)][0]
            frame.loc[i, "geometry"] = frame.loc[i, "geometry"].difference(pequene)
        result = self.verify(self.modified("missing-island", omit))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AssertionError", result.stderr)

    def test_crs_label_cannot_hide_a_coordinate_shift(self):
        def shift(frame):
            frame["geometry"] = frame.geometry.map(lambda g: translate(g, yoff=-0.13))
        result = self.verify(self.modified("shifted", shift))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AssertionError", result.stderr)

    def test_only_two_roster_gaps_change(self):
        previous = pd.read_csv(EVIDENCE.parent / "remaining-24/current-coverage.csv", keep_default_na=False)
        current = pd.read_csv(EVIDENCE / "current-coverage.csv", keep_default_na=False)
        self.assertEqual(len(current), 543)
        self.assertFalse(current.duplicated(["state_code", "pc_no"]).any())
        self.assertEqual(current.replacement_edition.ne("").sum(), 524)
        pd.testing.assert_frame_equal(previous[previous.state_code.ne("S05")], current[current.state_code.ne("S05")])
        self.assertEqual(current.loc[current.state_code.eq("S05"), "replacement_edition"].unique().tolist(),
                         ["historical-pc-goa-2004"])


if __name__ == "__main__":
    unittest.main()
