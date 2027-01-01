"""Publish an air-quality commit only after its GitHub guide check succeeds.

A temporary branch gives Actions the exact commit to check. Keep it until
the normal fast-forward push completes. A rebase needs a fresh check.
"""

import argparse
import json
import os
import subprocess
import sys
import time
import uuid

GUIDE = "check-llm-guide.yml"
REPO = "yashveeeeeeer/india-geodata"
WAIT_SECONDS = 300
DATA = "docs/projects/air-quality/data/"
OUTPUTS = ("docs/_data/air_quality.json", DATA + "latest.json")


def run(*args, check=True, env=None):
    return subprocess.run(args, check=check, env=env, stdout=subprocess.PIPE, text=True,
                          encoding="utf-8", errors="replace",
                          timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def push_candidate(ref, sha, hosted):
    args = ["push", "--quiet", f"--force-with-lease={ref}:", "origin", f"{sha}:{ref}"]
    if not hosted:
        run("git", *args)
        return
    # The checkout token suppresses push events. Override its HTTP header only
    # for this temporary ref. Keep credentials out of argv and git config.
    token = os.environ.get("AQ_CHECK_PUSH_TOKEN")
    if not token or token == os.environ.get("GH_TOKEN"):
        raise RuntimeError("AQ_CHECK_PUSH_TOKEN must allow push-triggered checks")
    run("git", "-c", "http.https://github.com/.extraheader=",
        "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
        *args, env={**os.environ, "GH_TOKEN": token})


def wait_for_guide(branch, sha):
    endpoint = (f"repos/{REPO}/actions/workflows/{GUIDE}/runs"
                f"?branch={branch}&head_sha={sha}&event=push&per_page=1")
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        response = run("gh", "api", endpoint, check=False)
        if response.returncode == 0:
            for job in json.loads(response.stdout)["workflow_runs"]:
                if (job["head_sha"], job["head_branch"], job["event"], job["status"]) != (
                        sha, branch, "push", "completed"):
                    continue
                if job["conclusion"] != "success":
                    raise RuntimeError(f"Guide check did not pass: {job['html_url']}")
                suite = job["check_suite_id"]
                checks = run("gh", "api", f"repos/{REPO}/check-suites/{suite}/check-runs")
                matches = [c for c in json.loads(checks.stdout)["check_runs"]
                           if c["name"] == "LLM guide coverage" and c["app"]["id"] == 15368
                           and c["head_sha"] == sha and c["check_suite"]["id"] == suite]
                if len(matches) == 1 and matches[0]["status"] == "completed":
                    if matches[0]["conclusion"] != "success":
                        raise RuntimeError(f"Required check did not pass: {job['html_url']}")
                    print(f"Guide check success: {job['html_url']}", flush=True)
                    return
        time.sleep(5)
    raise RuntimeError(f"Timed out waiting for LLM guide coverage on push to {branch} ({sha})")


def publish_once(target, hosted):
    sha = run("git", "rev-parse", "HEAD").stdout.strip()
    dest = f"refs/heads/{target}"
    remote = run("git", "ls-remote", "--exit-code", "origin", dest).stdout.split()[0]
    if remote == sha:
        return True
    if remote != run("git", "rev-parse", "HEAD^").stdout.strip():
        return False  # Let the caller rebase before starting the check.

    paths = run("git", "diff", "--name-only", "--no-renames", "-z", remote, sha).stdout
    for path in paths.rstrip("\0").split("\0"):
        if path not in OUTPUTS and not path.startswith((DATA + "daily/", DATA + "series/")):
            raise RuntimeError(f"Unexpected file in air quality commit: {path}")

    branch = "aq-check/" + uuid.uuid4().hex
    ref = f"refs/heads/{branch}"
    print(f"Checking {sha} on {branch}", flush=True)
    push_candidate(ref, sha, hosted)
    try:
        wait_for_guide(branch, sha)
        result = run("git", "push", "--quiet", "origin", f"{sha}:{dest}", check=False)
        tip = run("git", "ls-remote", "--exit-code", "origin", dest).stdout.split()[0]
        if tip == sha:
            return True
        if tip == remote or result.returncode == 0:
            raise RuntimeError(f"Cannot confirm publication of {sha} to {dest}, remote is {tip}")
        return False  # Only a changed parent warrants another check after a rebase.
    finally:
        # Only delete our own temporary ref, and only if it has not moved.
        try:
            run("git", "push", "--quiet", f"--force-with-lease={ref}:{sha}", "origin", f":{ref}")
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Could not remove {branch}: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Let the local publisher handle rebases")
    args = parser.parse_args()
    hosted = os.environ.get("GITHUB_ACTIONS") == "true"
    target = os.environ["GITHUB_REF_NAME"] if hosted else "main"
    if hosted and (target != "main" or os.environ.get("GITHUB_REPOSITORY") != REPO):
        raise RuntimeError("Hosted publication requires the upstream main branch")
    for attempt in range(3):
        if publish_once(target, hosted):
            return 0
        if args.once:
            return 1
        if attempt == 2:
            break
        run("git", "pull", "--rebase", "--autostash", "origin", target)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
