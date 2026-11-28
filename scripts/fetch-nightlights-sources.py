#!/usr/bin/env python3
"""Download only the exact raster files listed in a pinned source manifest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import urllib.request

from constituency_data import digest


def fetch(item, cache):
    target = cache / item["folder"] / item["name"]
    algorithm = "sha256" if "sha256" in item else "md5"
    if target.exists() and target.stat().st_size == item["bytes"] and digest(target, algorithm) == item[algorithm]:
        return target.name + " already verified"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(item["url"], headers={"User-Agent": "india-geodata"})
    with urllib.request.urlopen(request, timeout=180) as source, temporary.open("wb") as out:
        while chunk := source.read(4 << 20):
            out.write(chunk)
    if temporary.stat().st_size != item["bytes"] or digest(temporary, algorithm) != item[algorithm]:
        raise ValueError(f"Publisher checksum or size mismatch: {target.name}")
    temporary.replace(target)
    return target.name + " verified"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("data/remote-sensing/nightlights-boundaries/sources.json"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/ntl"))
    parser.add_argument("--series", nargs="*")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    items = json.loads(args.manifest.read_text(encoding="utf-8"))
    if args.series:
        items = [i for i in items if i["series"] in args.series]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(lambda item: fetch(item, args.cache), items):
            print(result, flush=True)


if __name__ == "__main__":
    main()
