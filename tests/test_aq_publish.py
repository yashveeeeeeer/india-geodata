"""Publication must wait for a real guide run on the exact air-quality commit."""

from contextlib import chdir
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import aq_publish as publisher


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


class PublishTests(unittest.TestCase):
    def setUp(self):
        # Local bare remotes need no network credentials.
        token = patch.object(os, "environ", dict(os.environ, AQ_CHECK_PUSH_TOKEN="test"))
        token.start()
        self.addCleanup(token.stop)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        git("init", "--quiet", "--bare", "--initial-branch=main", "remote.git")
        git("init", "--quiet", "--initial-branch=main", "publisher")
        self.enterContext(chdir("publisher"))
        git("config", "user.name", "Publisher Test")
        git("config", "user.email", "publisher@example.org")
        git("remote", "add", "origin", str(Path("../remote.git").resolve()))
        self.latest = Path(publisher.DATA) / "latest.json"
        self.base = self.commit(self.latest, "initial")
        git("push", "--quiet", "origin", "HEAD:main")

    def commit(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        git("add", "--", str(path))
        git("commit", "--quiet", "-m", value)
        return git("rev-parse", "HEAD")

    def test_publish_only_after_success_and_remove_temporary_branch(self):
        sha = self.commit(self.latest, "refresh")
        for hosted in (True, False):
            with self.subTest(hosted=hosted):
                def check(branch, candidate):
                    self.assertEqual(sha, candidate)
                    self.assertEqual(git("ls-remote", "origin", branch).split()[0], sha)
                    self.assertEqual(git("ls-remote", "origin", "main").split()[0], self.base)
                with patch.object(publisher, "wait_for_guide", side_effect=check) as wait:
                    self.assertTrue(publisher.publish_once("main", hosted))
                    wait.assert_called_once()
                self.assertEqual(git("ls-remote", "--heads", "origin"), sha + "\trefs/heads/main")
                self.base = sha
                sha = self.commit(self.latest, "next " + str(hosted))

    def test_failed_check_keeps_main_and_cleans_up(self):
        self.commit(self.latest, "refresh")
        with patch.object(publisher, "wait_for_guide", side_effect=RuntimeError("failed")):
            with self.assertRaisesRegex(RuntimeError, "failed"):
                publisher.publish_once("main", True)
        self.assertEqual(git("ls-remote", "--heads", "origin"), self.base + "\trefs/heads/main")

    def test_unrelated_files_cannot_be_published(self):
        self.commit(Path("data/new/metadata.json"), "dataset")
        with self.assertRaisesRegex(RuntimeError, "Unexpected file"):
            publisher.publish_once("main", False)
        self.assertEqual(git("ls-remote", "--heads", "origin"), self.base + "\trefs/heads/main")

    def test_changed_parent_requires_rebase_before_check(self):
        self.commit(self.latest, "first")
        self.commit(self.latest, "second")
        with patch.object(publisher, "wait_for_guide") as wait:
            self.assertFalse(publisher.publish_once("main", False))
            wait.assert_not_called()

    def test_no_changes_do_not_start_a_check(self):
        with patch.object(publisher, "wait_for_guide") as wait:
            self.assertTrue(publisher.publish_once("main", False))
            wait.assert_not_called()


class WorkflowTests(unittest.TestCase):
    def response(self, sha="candidate", result="success", event="push"):
        run = {"head_sha": sha, "head_branch": "aq-check/test", "status": "completed",
               "event": event, "check_suite_id": 42, "conclusion": result, "html_url": "run"}
        return subprocess.CompletedProcess([], 0, json.dumps({"workflow_runs": [run]}))

    def checks(self, **overrides):
        check = {"name": "LLM guide coverage", "app": {"id": 15368}, "check_suite": {"id": 42},
                 "head_sha": "candidate", "status": "completed", "conclusion": "success"}
        return subprocess.CompletedProcess([], 0, json.dumps({"check_runs": [check | overrides]}))

    @patch.object(publisher.time, "sleep")
    def test_require_push_and_context_on_same_sha_app_and_suite(self, sleep):
        results = [self.response("other"), self.response(event="workflow_dispatch")]
        for wrong in ({"app": {"id": 1}}, {"name": "other"}, {"check_suite": {"id": 1}},
                      {"head_sha": "other"}, {"status": "queued"}, {}):
            results += [self.response(), self.checks(**wrong)]
        with patch.object(publisher, "run", side_effect=results) as run:
            publisher.wait_for_guide("aq-check/test", "candidate")
            self.assertEqual(sleep.call_count, 7)
            self.assertIn("event=push", run.call_args_list[0].args[-1])
            self.assertIn("check-suites/42/check-runs", run.call_args.args[-1])

    def test_failed_cancelled_or_skipped_runs_stop_publication(self):
        for result in ("failure", "cancelled", "skipped"):
            with patch.object(publisher, "run", return_value=self.response(result=result)):
                with self.assertRaisesRegex(RuntimeError, "did not pass"):
                    publisher.wait_for_guide("aq-check/test", "candidate")
        with patch.object(publisher, "run", side_effect=[self.response(), self.checks(conclusion="skipped")]):
            with self.assertRaisesRegex(RuntimeError, "did not pass"):
                publisher.wait_for_guide("aq-check/test", "candidate")

    def test_no_result_times_out(self):
        with patch.object(publisher, "WAIT_SECONDS", 0):
            with self.assertRaisesRegex(RuntimeError, "Timed out"):
                publisher.wait_for_guide("aq-check/test", "candidate")

    def test_missing_or_default_hosted_token_stops_before_push(self):
        for token in ("", "checkout"):
            with patch.object(os, "environ", dict(os.environ, AQ_CHECK_PUSH_TOKEN=token, GH_TOKEN="checkout")):
                with patch.object(publisher, "run") as run:
                    with self.assertRaisesRegex(RuntimeError, "AQ_CHECK_PUSH_TOKEN"):
                        publisher.push_candidate("refs/heads/aq-check/test", "candidate", True)
                    run.assert_not_called()
