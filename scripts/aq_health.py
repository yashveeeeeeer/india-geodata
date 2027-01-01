"""Reconcile schedule and published data signals once per air quality pipeline."""

import json
import os
import re
from datetime import datetime, timezone
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/projects/air-quality/data"
SITE = "https://yashveeeeeeer.github.io/india-geodata/projects/air-quality/data/"
WORKFLOWS = {"daily": ("aq-daily-rebuild.yml", 96), "hourly": ("aq-hourly.yml", 24)}
LEGACY = {
    "daily": ("Air quality daily rebuild has stopped running",),
    "hourly": ("Air quality data is stale", "Air quality hourly has stopped running"),
}
BOT = "github-actions[bot]"


def api(path, payload=None):
    args = ["gh", "api", "repos/" + os.environ["GITHUB_REPOSITORY"] + "/issues" + path]
    if payload is None:
        args += ["--paginate", "--slurp"]
    else:
        args += ["--method", "PATCH" if path else "POST", "--input", "-"]
    result = subprocess.run(args, input=json.dumps(payload) if payload else None,
                            text=True, capture_output=True, timeout=90, check=True)
    return json.loads(result.stdout)


def reconcile(issues, topic, faults, recovered):
    """Keep a single bot report. Ages, timestamps and repeated runs are not transitions."""
    prefix = f"<!-- aq-health:{topic} "
    matches = [i for i in issues if "pull_request" not in i and i["user"]["login"] == BOT
               and ((i.get("body") or "").startswith(prefix) or
                    (i["title"] in LEGACY[topic] and
                     "Checked by .github/workflows/aq-" in (i.get("body") or "")))]
    if not faults:
        if recovered:
            for i in matches:
                api(f"/{i['number']}", {"state": "closed"})
        return
    title = "Air quality " + ("daily rebuild" if topic == "daily" else "hourly feed")
    marker = prefix + ",".join(sorted(faults)) + " -->"
    hint = ("Check the aq-live archive, the fold, the push-triggered guide check and Pages."
            if topic == "daily" else
            "Inspect CPCB connectivity, the local publisher log, aq-live and Pages. "
            "A hosted fetch can time out without failing its workflow.")
    workflow = WORKFLOWS[topic][0]
    url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{workflow}"
    body = (marker + "\nConditions when this report last changed\n\n```\n"
            + "\n".join(faults.values()) + "\n```\n\n" + hint + f" [Latest runs]({url})")
    if not matches:
        api("", {"title": title + " needs attention", "body": body})
    else:
        issue = min(matches, key=lambda i: i["number"])
        if not issue["body"].startswith(marker):
            api(f"/{issue['number']}", {"title": title + " needs attention", "body": body})


def check(script, *args):
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                            text=True, stdout=subprocess.PIPE, timeout=180)
    print(result.stdout, flush=True)
    return result.returncode, result.stdout.strip()


def public_status(topic):
    """Allow a deployment window. A delayed response must not confirm recovery."""
    path, key = ("daily/index.json", "to") if topic == "daily" else ("latest.json", "updated")
    expected = json.loads((DATA / path).read_bytes())
    for attempt in range(3):
        try:
            with urllib.request.urlopen(SITE + path, timeout=20) as response:
                actual = json.load(response)
            if topic == "daily":
                with urllib.request.urlopen(SITE + "daily/national.json", timeout=20) as response:
                    strip = json.load(response)
                if strip != json.loads((DATA / "daily/national.json").read_bytes()):
                    return "a different national series", expected[key]
            if actual != expected and actual[key] == expected[key]:
                return f"different content for {actual[key]}", expected[key]
            return actual[key], expected[key]
        except (OSError, ValueError, KeyError, TypeError):
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def deploying(topic):
    # The deployment and watchdog start together. A scheduled observation
    # during a normal Pages build should neither open nor resolve an incident.
    path = "daily" if topic == "daily" else "latest.json"
    stamp = subprocess.check_output(["git", "log", "-1", "--format=%ct", "--", str(DATA / path)],
                                    text=True)
    return 0 <= datetime.now(timezone.utc).timestamp() - int(stamp) < 1800


def monitor():
    issues = [i for page in api("?state=open&per_page=100") for i in page]
    code, report = check("check-aq-freshness.py", "--max-age-hours", "8")
    signals = {}
    for line in report.splitlines():
        match = re.fullmatch(r"(FRESH|STALE|MISSING|UNREADABLE) (\w+): .*", line)
        if match:
            state, key = match.groups()
            signals[key] = state, line
    complete = (code in (0, 1, 2) and set(signals) == {"feed", "record", "marks", "card", "strip"}
                and (code == 0) == all(s == "FRESH" for s, _ in signals.values()))
    errors = not complete
    for topic, (workflow, hours) in WORKFLOWS.items():
        faults = {}
        status, runs = check("check-aq-runs.py", "--workflow", workflow, "--quiet-hours", str(hours),
                             "--failures", "1" if topic == "daily" else "3")
        confirmed = complete and status == 0 and runs.startswith("RUNNING ")
        known = status == 0 and runs.startswith(("RUNNING ", "PENDING ", "NEW "))
        if status == 1 and runs.startswith(("FAILING ", "DISABLED ", "SILENT ", "MISSING ")):
            known = True
            faults[runs.split()[0]] = runs
        elif not known:
            errors = True
        for key, (state, line) in signals.items():
            if (key == "feed") == (topic == "hourly") and state != "FRESH":
                faults[f"{state}-{key}"] = line
        try:
            actual, expected = public_status(topic)
            print(f"{topic} Pages {actual}, checkout {expected}")
            if actual != expected:
                confirmed = False
                if not deploying(topic):
                    faults["DEPLOYMENT"] = f"Pages shows {actual}, main has {expected}. Check deployment."
                elif not faults:
                    continue
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"Cannot verify {topic} on Pages: {exc}", file=sys.stderr)
            confirmed = False
            errors = True
        if faults or (complete and known):
            reconcile(issues, topic, faults, confirmed)
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(monitor())
