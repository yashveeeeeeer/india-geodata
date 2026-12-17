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


def run(*args, check=True):
    return subprocess.run(args, check=check, stdout=subprocess.PIPE, text=True,
                          encoding="utf-8", errors="replace",
                          timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def wait_for_guide(branch, sha, hosted):
    if hosted:
        run("gh", "workflow", "run", GUIDE, "--repo", REPO, "--ref", branch)
    event = "workflow_dispatch" if hosted else "push"
    endpoint = (f"repos/{REPO}/actions/workflows/{GUIDE}/runs"
                f"?branch={branch}&head_sha={sha}&event={event}&per_page=1")
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        response = run("gh", "api", endpoint, check=False)
        if response.returncode == 0:
            for job in json.loads(response.stdout)["workflow_runs"]:
                if job["head_sha"] != sha or job["head_branch"] != branch:
                    continue
                if job["status"] == "completed":
                    print(f"Guide check {job['conclusion']}: {job['html_url']}", flush=True)
                    if job["conclusion"] != "success":
                        raise RuntimeError("Guide check did not pass")
                    return
        time.sleep(5)
    raise RuntimeError(f"Timed out waiting for the guide check on {sha}")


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
    run("git", "push", "--quiet", f"--force-with-lease={ref}:", "origin", f"{sha}:{ref}")
    try:
        wait_for_guide(branch, sha, hosted)
        result = run("git", "push", "--quiet", "origin", f"{sha}:{dest}", check=False)
        return result.returncode == 0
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
