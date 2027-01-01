"""Exercise alert transitions without a GitHub connection."""

from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import runpy
import sys
import unittest
from unittest.mock import patch

from scripts import aq_health as health

sys.path.insert(0, str(health.ROOT / "scripts"))
runs = runpy.run_path(str(health.ROOT / "scripts/check-aq-runs.py"))
FRESH = "\n".join(f"FRESH {key}: ok" for key in ("feed", "record", "strip", "marks", "card"))


def scheduled(age, conclusion="success"):
    stamp = datetime.now(timezone.utc) - timedelta(hours=age)
    return {"event": "schedule", "run_started_at": stamp.isoformat(), "status": "completed",
            "conclusion": conclusion, "html_url": "run"}


class ArchiveTransferTests(unittest.TestCase):
    def test_download_requires_complete_matching_inventory(self):
        checker = runpy.run_path(str(health.ROOT / "scripts/aq_check_archive.py"))
        folder = Path(self.enterContext(TemporaryDirectory()))
        local = folder / "aq-2026-12-30.parquet"
        local.write_bytes(b"observations")
        entry = {"name": local.name, "digest": checker["digest"](local)}
        checker["check_download"](folder, [entry])
        for items in ([], [entry, entry | {"name": "aq-2026-12-29.parquet"}], [entry | {"digest": None}]):
            with self.assertRaises(ValueError):
                checker["check_download"](folder, items)
        local.write_bytes(b"truncated")
        with self.assertRaises(ValueError):
            checker["check_download"](folder, [entry])

    def test_readback_compares_download_with_local_file(self):
        checker = runpy.run_path(str(health.ROOT / "scripts/aq_check_archive.py"))
        folder = Path(self.enterContext(TemporaryDirectory()))
        local = folder / "aq-2026-12-30.parquet"
        local.write_bytes(b"expected")

        def download(command, **kwargs):
            self.assertEqual(command[1:3], ["release", "download"])
            (Path(command[-1]) / local.name).write_bytes(b"expected")

        with patch.object(checker["subprocess"], "run", side_effect=download):
            checker["check_upload"](local)
            local.write_bytes(b"additional hour")
            with self.assertRaisesRegex(ValueError, "readback"):
                checker["check_upload"](local)
            self.assertEqual(local.read_bytes(), b"additional hour")


class ObservationTests(unittest.TestCase):
    def test_index_update_alone_does_not_refresh_record(self):
        checks = runpy.run_path(str(health.ROOT / "scripts/check-aq-freshness.py"))
        folder = Path(self.enterContext(TemporaryDirectory()))
        daily = folder / "daily"
        daily.mkdir()
        date = datetime.now(timezone.utc).date().isoformat()
        (daily / "index.json").write_text(json.dumps({"to": date, "pollutants": {"CO": [date[:4]]}}))
        matrix = daily / f"CO-{date[:4]}.json"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(checks["check_record"](folder, 3), (2, date))
            for value, status in ((None, 1), ("-", 1), (False, 1), (0, 0), (1.5, 0)):
                matrix.write_text(json.dumps({"t": [date], "v": [[value]], "stations": ["site_3"]}))
                self.assertEqual(checks["check_record"](folder, 3), (status, date))


class RunTests(unittest.TestCase):
    def test_cases(self):
        failed = [scheduled(n, "failure") for n in (1, 2, 3)]
        manual = scheduled(0) | {"event": "workflow_dispatch"}
        for history, code, state in [
            ([scheduled(1)], 0, "RUNNING"), ([manual, scheduled(30)], 1, "SILENT"),
            ([], 1, "SILENT"), (failed, 1, "FAILING"), (failed[:2], 0, "PENDING"),
            ([scheduled(0), *failed], 0, "RUNNING"),
            ([scheduled(1) | {"status": "in_progress"}], 0, "PENDING"),
            ([scheduled(1) | {"run_started_at": "?"}], 2, "UNREADABLE"),
            ([scheduled(1) | {"status": "queued"}, scheduled(2)], 0, "PENDING"),
            ([scheduled(-10)], 2, "UNREADABLE"),
            ([scheduled(1, None)], 2, "UNREADABLE"),
            ([scheduled(1, "cancelled"), *failed], 1, "FAILING"),
        ]:
            with self.subTest(state=state):
                actual, line = runs["check_runs"](history, {}, 24, 3)
                self.assertEqual((actual, line.split()[0]), (code, state))

    def test_disabled(self):
        with redirect_stdout(io.StringIO()):
            for state in ["disabled_inactivity", "disabled_manually", "disabled_fork"]:
                self.assertEqual(runs["check_state"]({"state": state}), 1)
            self.assertEqual(runs["check_state"]({}), 2)


@patch.object(os, "environ", dict(os.environ, GITHUB_REPOSITORY="example/test", GITHUB_EVENT_NAME="schedule"))
class IncidentTests(unittest.TestCase):
    def setUp(self):
        self.issues = []
        self.writes = []
        self.enterContext(patch.object(health, "api", side_effect=self.github))
        self.deploying = self.enterContext(patch.object(health, "deploying", return_value=False))
        self.pages = self.enterContext(patch.object(health, "public_status", return_value=("a", "a")))

    def github(self, path, payload=None):
        if not payload:
            return [[], list(self.issues)]
        self.assertNotIn("comment", path)
        self.writes.append(path)
        if path:
            issue = next(i for i in self.issues if path == "/" + str(i["number"]))
            if "state" in payload:
                self.issues.remove(issue)
            else:
                issue.update(payload)
        else:
            self.issues.append(dict(payload, user={"login": health.BOT}, number=len(self.issues) + 1))

    def check(self, report=FRESH, daily=(0, "RUNNING schedule"), hourly=(0, "RUNNING schedule")):
        code = 0 if report == FRESH else 1
        with patch.object(health, "check", side_effect=[(code, report), daily, hourly]):
            return health.monitor()

    def test_stale_and_failed_one_report_then_transition_then_recovery(self):
        stale = FRESH.replace("FRESH record", "STALE record")
        self.check(stale, (1, "FAILING runs: 3"))
        self.check(stale.replace("ok", "older"), (1, "FAILING runs: 4"))
        self.assertEqual(self.writes, [""])
        self.assertIn("STALE record", self.issues[0]["body"])
        self.check(stale, (1, "DISABLED schedule"))
        self.check(stale, (1, "DISABLED schedule"))
        self.check(daily=(0, "PENDING schedule"))
        self.assertEqual(self.writes, ["", "/1"])
        self.check()
        self.check()
        self.assertEqual(self.writes, ["", "/1", "/1"])
        self.assertFalse(self.issues)

    def test_legacy_exact_bot_only_and_independent_outages(self):
        for number, author in enumerate(["person", health.BOT], 1):
            self.issues.append(dict(title=health.LEGACY["hourly"][0], number=number,
                                    body="Checked by .github/workflows/aq-freshness.yml",
                                    user={"login": author}))
        self.check(FRESH.replace("FRESH feed", "STALE feed"), daily=(1, "SILENT schedule"))
        self.assertEqual(self.writes, ["", "/2"])
        self.check()
        self.assertEqual([i["number"] for i in self.issues], [1])

    def test_monitor_error_or_delayed_pages_never_closes(self):
        self.check(daily=(1, "SILENT schedule"))
        self.assertEqual(self.check(daily=(2, "UNREADABLE runs")), 2)
        self.assertEqual(self.check("Traceback"), 2)
        self.pages.side_effect = [("old", "new"), ("a", "a")]
        self.check()
        self.assertIn("DEPLOYMENT", self.issues[0]["body"])
        self.pages.side_effect = OSError("offline")
        self.assertEqual(self.check(), 2)
        self.assertEqual(len(self.issues), 1)

    def test_deployment_delay_and_partial_failure(self):
        self.deploying.return_value = True
        self.pages.return_value = ("old", "new")
        self.check()
        self.assertFalse(self.issues)
        self.assertEqual(self.check("Traceback", daily=(1, "DISABLED schedule")), 2)
        self.assertEqual(len(self.issues), 1)

    def test_no_fault_no_write(self):
        self.check()
        self.assertEqual(self.writes, [])
