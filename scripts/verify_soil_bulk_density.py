#!/usr/bin/env python3
"""Compare shipped example CSV values with independently requested WCS cells.

The extraction tool reads WebDAV tiles. This check uses MapServer WCS and
rasterio/GDAL reprojection. WCS currently changes masked cells to zero without
a nodata tag; the CSV must retain their WebDAV mask instead.
"""
import argparse
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import requests
from rasterio.io import MemoryFile
from rasterio.warp import transform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    selected = [r for r in rows if r["id"] == "north-india-example" or r["statistic"] == "mean"]
    session = requests.Session()
    checks = []
    for row in selected:
        xs, ys = transform("EPSG:4326", "+proj=igh +datum=WGS84 +units=m +no_defs",
                           [float(row["longitude"])], [float(row["latitude"])])
        left, bottom = math.floor(xs[0] / 250) * 250, math.floor(ys[0] / 250) * 250
        params = [("SERVICE", "WCS"), ("VERSION", "2.0.1"), ("REQUEST", "GetCoverage"),
                  ("COVERAGEID", row["source_layer"]), ("FORMAT", "image/tiff"),
                  ("SUBSET", f"X({left},{left+250})"), ("SUBSET", f"Y({bottom},{bottom+250})")]
        response = session.get("https://maps.isric.org/mapserv/bdod", params=params, timeout=(20, 120))
        response.raise_for_status()
        with MemoryFile(response.content) as memory, memory.open() as dataset:
            if dataset.shape != (1, 1) or dataset.res != (250, 250):
                raise AssertionError("Unexpected WCS grid")
            actual = int(dataset.read(1)[0, 0])
            expected = int(row["bdod_cg_cm3"]) if row["bdod_cg_cm3"] else None
            if expected is not None:
                assert actual == expected, (row, actual)
                assert float(row["bulk_density_g_cm3"]) == expected / 100
            else:
                assert row["status"] == "nodata" and row["bulk_density_g_cm3"] == ""
                assert actual in (0, -32768), (row, actual)
            checks.append({"id": row["id"], "longitude": float(row["longitude"]),
                           "latitude": float(row["latitude"]), "layer": row["source_layer"],
                           "webdav_raw_value": expected, "wcs_raw_value": actual,
                           "wcs_nodata_tag": dataset.nodata, "url": response.url,
                           "response_sha256": hashlib.sha256(response.content).hexdigest(),
                           "result": "equal" if expected is not None else "source_mask_preserved"})
            print(row["id"], row["source_layer"], expected, actual, flush=True)
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "checks": checks,
              "comparison": "Independent WCS requests versus WebDAV extraction; all six depths and four statistics",
              "nodata_note": "WCS returned zero without a nodata tag for source-masked cells. Extraction uses the original WebDAV -32768 mask.",
              "csv_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
