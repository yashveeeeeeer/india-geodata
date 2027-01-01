"""Check the raster and scan links inside downloaded map sheet indexes.

Run with an authenticated GitHub CLI and Python 3.10 or later:
    python scripts/verify_sheet_links.py cleaned-open-series-lookup.csv

The check compares each URL with GitHub's published asset inventory. It does
not download imagery, verify image bytes or assess georeferencing accuracy.
"""
import argparse
import csv
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path


ASSET = re.compile(
    r"https://github\.com/([\w.-]+)/([\w.-]+)/releases/download/([\w.-]+)/([\w.-]+)",
    re.ASCII,
)


def read_links(paths):
    by_release = defaultdict(dict)
    count = 0
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.DictReader(stream)
            fields = rows.fieldnames or []
            columns = [name for name in fields if name.endswith("_url")]
            if ("item_id" not in fields or "raster_url" not in columns
                    or len(columns) != 2 or not {"scan_url", "original_url"}.intersection(columns)
                    or len(fields) != len(set(fields))):
                raise ValueError(f"{path} has no recognized sheet index header")
            seen = set()
            for row in rows:
                where = f"{path}:{rows.line_num}"
                item = (row["item_id"] or "").strip()
                if not item or item in seen or None in row:
                    raise ValueError(f"{where} has a missing or repeated item ID or extra fields")
                seen.add(item)
                if row[columns[0]] == row[columns[1]]:
                    raise ValueError(f"{where} repeats the same URL in both columns")
                for field in columns:
                    link = row[field] or ""
                    match = ASSET.fullmatch(link)
                    if not match or any(part in (".", "..") for part in match.groups()):
                        raise ValueError(f"{where} has an invalid {field}")
                    owner, repo, tag, _ = match.groups()
                    by_release[owner, repo, tag].setdefault(link, f"{where} {field}")
                    count += 1
            if not seen:
                raise ValueError(f"{path} has no data rows")
    return by_release, count


def published_urls(owner, repo, tag):
    endpoint = f"repos/{owner}/{repo}/releases/tags/{tag}"
    release = json.loads(subprocess.check_output(["gh", "api", "--hostname", "github.com", endpoint]))
    if release["draft"] or release["tag_name"] != tag:
        raise ValueError(f"Expected a published release for {owner}/{repo} {tag}")
    return {asset["browser_download_url"] for asset in release["assets"]
            if asset["state"] == "uploaded" and asset["size"] > 0}


def verify(paths):
    grouped, count = read_links(paths)
    missing = []
    for release, links in grouped.items():
        published = published_urls(*release)
        for url, where in links.items():
            if url not in published:
                missing.append(f"{where} missing or empty asset {url}")
    if missing:
        raise ValueError(f"{len(missing)} unavailable assets\n" + "\n".join(missing[:20]))
    return count, sum(map(len, grouped.values())), len(grouped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    try:
        checks, unique, releases = verify(parser.parse_args().files)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + "\n")
    print(f"Checked {checks:,} links to {unique:,} assets in {releases} releases")
