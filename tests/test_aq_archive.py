"""Exercise archive integrity and identity across the two feed schemas."""

from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
append = runpy.run_path(str(ROOT / "scripts/append-aq-archive.py"))
fold = runpy.run_path(str(ROOT / "scripts/rebuild-aq-from-archive.py"))
fetch = runpy.run_path(str(ROOT / "scripts/fetch-aq-latest.py"))
freshness = runpy.run_path(str(ROOT / "scripts/check-aq-freshness.py"))
REGISTRY = [{"id": site, "name": "Shared"} for site in ("A", "B")]
ROW = {"station": "Shared", "last_update": "12-12-2026 17:00:00", "pollutant_id": "CO",
       "avg_value": 24, "city": "City", "state": "State"}


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_empty_or_damaged_source_aborts_fold(self):
        with self.assertRaises(ValueError):
            fold["read_archive"](self.root)
        pd.DataFrame([ROW]).to_parquet(self.root / "aq-one.parquet")
        other = self.root / "aq-two.parquet"
        pd.DataFrame([]).to_parquet(other)
        with self.assertRaises(ValueError):
            fold["read_archive"](self.root)
        other.write_bytes(b"broken parquet")
        with self.assertRaises(ValueError):
            fold["read_archive"](self.root)

    def test_publisher_id_beats_label_and_retries_do_not_double_count(self):
        rows = [ROW | {"site_id": site} for site in ("A", "B", "unknown")]
        frame = append["normalise"](pd.DataFrame(rows + rows))
        self.assertEqual(len(frame), 3)
        with self.assertRaisesRegex(ValueError, "legacy"):
            append["normalise"](pd.DataFrame(rows + [ROW]))
        daily, _ = fold["station_daily"](frame, REGISTRY)
        self.assertEqual(set(daily.station_id), {"A", "B"})
        self.assertEqual(list(daily.avg_value), [0.48, 0.48])
        cities = [{"id": "c", "name": "City", "state": "State"}]
        result = fetch["aggregate"](rows, cities, REGISTRY)
        self.assertEqual(result[4], 3)
        by_id = result[1]
        self.assertEqual(by_id["CO"], {"A": 0.48, "B": 0.48})
        single = fetch["aggregate"](rows[2:], cities, REGISTRY[:1])[1]
        self.assertFalse(single)

    def test_legacy_replay_removes_only_affected_cells(self):
        legacy = append["normalise"](pd.DataFrame([ROW])).drop(columns=["site_id"])
        for stations in (REGISTRY, list(reversed(REGISTRY))):
            daily, omitted = fold["station_daily"](legacy, stations)
            self.assertTrue(daily.empty)
            self.assertEqual(omitted["CO", "2026-12-12"], {"A", "B"})
        path = self.root / "CO-2026.json"
        path.write_text(json.dumps(dict(t=["2026-12-11", "2026-12-12"],
                                        stations=["B", "C"], v=[[3, None], [4, 5]])))
        for _ in range(2):
            fold["merge_daily_matrix"](path, "CO", "2026", {}, omitted)
            self.assertEqual(json.loads(path.read_bytes())["v"], [[3, None], [None, 5]])
        fold["merge_daily_matrix"](path, "CO", "2026", {"2026-12-12": {"B": 1}}, omitted)
        self.assertEqual(json.loads(path.read_bytes())["v"][-1], [1, 5])

    def test_malformed_snapshot_stops_upload(self):
        (self.root / "aq-incomplete.csv").write_text("station,site_id\n")
        with self.assertRaises(ValueError):
            append["read_snapshots"](self.root)
        with self.assertRaises(ValueError):
            append["normalise"](pd.DataFrame([ROW | {"last_update": ""}]))

    def test_feed_age_uses_observation_time_only(self):
        path = self.root / "feed.json"
        now = datetime.now(timezone.utc)
        for offset, code in ((0, 0), (12, 1), (-3, 2), (None, 2)):
            doc = {"fetched": now.isoformat(), "stations": 1, "pollutants": {"CO": {"c": 0.2}}}
            if offset is not None:
                doc["updated"] = (now - timedelta(hours=offset)).isoformat()
            path.write_text(json.dumps(doc))
            with patch.object(sys, "argv", ["check", "--only", "feed", "--path", str(path)]):
                self.assertEqual(freshness["main"](), code)
