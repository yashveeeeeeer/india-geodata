#!/usr/bin/env python3
"""Verify public release downloads without credentials against the packaged file hashes."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess

from constituency_data import digest


def retrieve(record, output):
    assert Path(record["file"]).name == record["file"]
    assert record["url"].startswith("https://github.com/yashveeeeeeer/india-geodata/releases/download/")
    path = output / record["file"]
    receipt = path.with_name(path.name + ".receipt.json")
    if path.exists() and receipt.exists():
        previous = json.loads(receipt.read_text())
        if previous["url"] == record["url"] and path.stat().st_size == record["bytes"] and digest(path) == record["sha256"]:
            return previous
    partial = path.with_name(path.name + ".partial")
    result = subprocess.run(["curl.exe" if os.name == "nt" else "curl", "--fail", "--silent", "--show-error",
                             "--location", "--retry", "4", "--retry-all-errors", "--max-time", "600",
                             "--output", str(partial), "--write-out", "%{http_code}", record["url"]],
                            check=True, capture_output=True, text=True)
    assert result.stdout.strip() == "200", result.stdout
    actual = digest(partial)
    assert actual == record["sha256"] and partial.stat().st_size == record["bytes"], record["file"]
    partial.replace(path)
    report = {"file": record["file"], "url": record["url"], "bytes": path.stat().st_size,
              "sha256": actual, "http_status": 200, "credentials_used": False,
              "downloaded_at_utc": datetime.now(timezone.utc).isoformat()}
    receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    records = json.loads(args.index.read_text())
    assert len({r["file"] for r in records}) == len(records)
    args.output.mkdir(parents=True, exist_ok=True)
    verified = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        for task in as_completed([executor.submit(retrieve, record, args.output) for record in records]):
            verified.append(task.result())
            if len(verified) % 10 == 0:
                print(len(verified), "/", len(records), "public downloads verified", flush=True)
    verified.sort(key=lambda r: r["file"])
    report = {"code_sha256": digest(__file__), "index_sha256": digest(args.index),
              "checked_at_utc": datetime.now(timezone.utc).isoformat(), "files": len(verified),
              "all_checks_passed": True, "checks": verified}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(len(verified), "public file sizes and hashes matched", flush=True)


if __name__ == "__main__":
    main()
