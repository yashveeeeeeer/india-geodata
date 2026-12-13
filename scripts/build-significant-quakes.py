"""Preserve NOAA's India subset and flag possible overlaps with dated USGS events."""
import argparse
import gzip
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import shapely
from pyproj import Geod

from india_release import ROOT, digest, gis, manifest, outline, points, table

GEOD = Geod(ellps="WGS84")


def check_coverage(items):
    """Compare the published period with every NOAA record, including unmapped events."""
    years = [event["year"] for event in items]
    first, last = min(years), max(years)
    start = f"{-first} BCE" if first < 0 else str(first)
    period = f"{start} to {last}"
    folder = ROOT / "data/environment/earthquake-impacts"
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    if metadata["coverage"]["temporal"].partition(" in ")[0] != period:
        raise ValueError(f"Expected earthquake metadata to cover {period}")
    if period not in (folder / "README.md").read_text(encoding="utf-8"):
        raise ValueError(f"Expected earthquake README to cover {period}")


def compare(event, usgs):
    if not all(k in event for k in ("month", "day", "hour", "minute", "longitude", "latitude")):
        return {"match_status": "insufficient_fields"}
    t = datetime(*(event[k] for k in ("year", "month", "day", "hour", "minute")))
    t += timedelta(seconds=event.get("second", 0))
    close = usgs[(usgs.time_utc - t).abs() <= timedelta(seconds=60)]
    candidates = []
    for r in close.itertuples():
        distance = GEOD.inv(event["longitude"], event["latitude"], r.longitude, r.latitude)[2]
        if math.isfinite(distance) and distance <= 50000:
            candidates.append({"candidate_usgs_id": r.event_id, "distance_km": round(distance / 1000, 3),
                               "delta_s": round(abs((r.time_utc - t).total_seconds()), 3)})
    if len(candidates) == 1:
        return {"match_status": "candidate", **candidates[0]}
    return {"match_status": "multiple_candidates" if candidates else "no_candidate"}


def build(source, usgs_file, out):
    records = json.loads(source.read_bytes())
    items = records["items"]
    if not items or len(items) != records["totalItems"] or not all(e["country"] == "INDIA" for e in items):
        raise ValueError("Truncated or unfiltered NOAA response")
    check_coverage(items)
    if digest(usgs_file) != "192e8e93254d13c453f93c0ef334779395120de441d049310adf1be86d43f71c":
        raise ValueError("Expected USGS India 2026-11-29")
    usgs = pd.read_csv(usgs_file)
    usgs.time_utc = pd.to_datetime(usgs.time_utc, format="ISO8601", utc=True).dt.tz_localize(None)
    country = outline()
    for event in items:
        event["scope"] = "missing_coordinates"
        if "longitude" in event and "latitude" in event:
            inside = shapely.intersects_xy(country, event["longitude"], event["latitude"])
            event["scope"] = "inside" if inside else "outside"
        if event["year"] < 1900:
            event["match_status"] = "before_usgs_period"
        elif event["scope"] == "inside":
            event.update(compare(event, usgs))
        else:
            event["match_status"] = "outside_comparison"
    frame = pd.DataFrame(items).convert_dtypes().sort_values(["year", "month", "day", "id"])
    if not frame.id.is_unique or not frame.candidate_usgs_id.dropna().is_unique:
        raise ValueError("Inspect repeated event IDs")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "hazel-india.json.gz").open("wb") as f:
        f.write(gzip.compress(source.read_bytes(), mtime=0))
    table(out / "significant-earthquakes.csv", frame)
    mapped = points(frame.loc[frame.scope != "missing_coordinates"].copy())
    gis(out / "significant-earthquakes.gpkg", mapped)
    gis(out / "significant-earthquakes.geojson.zip", mapped)
    manifest(out, [source, usgs_file], {"events": len(items), "scope": frame.scope.value_counts().to_dict(),
             "comparison": frame.match_status.value_counts().to_dict(),
             "historic_inside": int(((frame.year < 1900) & (frame.scope == "inside")).sum())})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "usgs_file", "out"):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
