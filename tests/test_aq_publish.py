"""Publication must wait for a real guide run on the exact air-quality commit."""

from contextlib import chdir
import json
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
                def check(branch, candidate, on_actions):
                    self.assertEqual(sha, candidate)
                    self.assertEqual(hosted, on_actions)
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
    def response(self, sha="candidate", result="success"):
        run = {"head_sha": sha, "head_branch": "aq-check/test", "status": "completed",
               "conclusion": result, "html_url": "https://example.org/run"}
        return subprocess.CompletedProcess([], 0, json.dumps({"workflow_runs": [run]}))

    @patch.object(publisher.time, "sleep")
    def test_dispatch_only_for_hosted_jobs_and_ignore_other_commits(self, sleep):
        for hosted in (True, False):
            results = [self.response("other"), self.response()]
            if hosted:
                results.insert(0, None)
            with patch.object(publisher, "run", side_effect=results) as run:
                publisher.wait_for_guide("aq-check/test", "candidate", hosted)
                first = run.call_args_list[0].args
                self.assertEqual(first[:3] == ("gh", "workflow", "run"), hosted)
                self.assertIn("head_sha=candidate", run.call_args.args[-1])
                self.assertIn("workflow_dispatch" if hosted else "event=push", run.call_args.args[-1])
                sleep.assert_called_once()
                sleep.reset_mock()

    def test_failed_cancelled_or_skipped_runs_stop_publication(self):
        for result in ("failure", "cancelled", "skipped"):
            with patch.object(publisher, "run", return_value=self.response(result=result)):
                with self.assertRaisesRegex(RuntimeError, "did not pass"):
                    publisher.wait_for_guide("aq-check/test", "candidate", False)

    def test_no_result_times_out(self):
        with patch.object(publisher, "WAIT_SECONDS", 0):
            with self.assertRaisesRegex(RuntimeError, "Timed out"):
                publisher.wait_for_guide("aq-check/test", "candidate", False)
