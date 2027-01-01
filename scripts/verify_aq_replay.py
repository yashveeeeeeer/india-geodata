"""Cross-check the December 2026 replay from the pinned, name-only archive."""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

from aqi_scale import SCALE

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data/air-quality/replay-2026-12-30/assets.csv"
DATA = ROOT / "docs/projects/air-quality/data"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def registry(stations):
    exact, short = defaultdict(set), defaultdict(set)

    def key(value):
        return re.sub("[^a-z0-9]", "", value.lower())

    def base(label):
        return key(label.rsplit(" - ", 1)[0])

    for row in stations:
        exact[key(row["name"])].add(row["id"])
        short[base(row["name"])].add(row["id"])

    def resolve(label):
        ids = exact[key(label)] or short[base(label)]
        if len(ids) == 1:
            return next(iter(ids))

    return resolve


def read(source):
    with REGISTER.open(encoding="utf-8") as stream:
        files = list(csv.DictReader(stream))
    require(len(files) == len({r["file"] for r in files}) == 52, "Archive inventory mismatch")
    frames = []
    for row in files:
        path = source / row["file"]
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"],
                    f"Changed release asset {path}")
        frames.append(pd.read_parquet(path))
    data = pd.concat(frames, ignore_index=True)
    require(len(data) == 3355221, "Wrong observation count")
    require(not data.duplicated(["collected_at", "station", "pollutant_id"]).any(),
            "Repeated observation")
    return data


def verify(source, output):
    def load(path):
        return json.loads((output / path).read_bytes())

    resolve = registry(load("stations.json"))
    raw = read(source)
    raw["id"] = raw.station.map({s: resolve(s) for s in raw.station.unique()})
    raw["day"] = raw.collected_at.dt.strftime("%Y-%m-%d")
    coverage = load("coverage.json")
    cities = {k: v.get("city") for k, v in coverage["stationUnit"].items()}
    states = {k: "state-" + str(v["state"]) for k, v in coverage["cityUnit"].items() if v.get("state")}
    station_count = place_count = 0
    files = {}
    for pollutant, (y, x) in SCALE.items():
        selected = raw[(raw.pollutant_id == pollutant) & raw.avg_value.notna() & raw.id.notna()].copy()
        require(selected.avg_value.between(0, 500).all(), "Unexpected sub-index")
        selected["value"] = np.interp(selected.avg_value, x, y)
        expected = selected.groupby(["day", "id"]).value.mean()
        doc = load(f"daily/{pollutant}-2026.json")
        require(doc["t"] == sorted(set(doc["t"])) and doc["stations"] == sorted(set(doc["stations"])),
                "Repeated or unordered key")
        matrix = pd.DataFrame(doc["v"], columns=doc["stations"], index=doc["t"])
        values = matrix.stack().dropna()
        tolerance = 0.005001 if pollutant == "CO" else 0.050001
        delta = (expected - values.reindex(expected.index)).abs()
        require(len(values) == len(expected) and (delta <= tolerance).all(), f"{pollutant} matrix")
        station_count += len(values)
        frame = expected.reset_index()
        frame["city"] = frame.id.map(cities)
        city = frame.groupby(["city", "day"]).value.agg(["mean", "size"]).reset_index()
        city["state"] = city.city.map(states)
        both = pd.concat([city, city.assign(state="india")])
        units = both.groupby(["state", "day"]).agg({"mean": "mean", "size": "sum"})
        combined = pd.concat([city, units.reset_index().rename(columns={"state": "city"})])
        for key, group in combined.groupby("city"):
            if key not in files:
                files[key] = load(f"series/{key}/2026.json")
            series = files[key][pollutant]
            actual = dict(zip(series["t"], zip(series["v"], series["n"], strict=True), strict=True))
            require(series["t"] == sorted(group.day), f"{key} {pollutant} dates")
            for day, mean, n in zip(group.day, group["mean"], group["size"], strict=True):
                value, monitors = actual[day]
                require(monitors == n and abs(value - mean) <= tolerance, f"{key} {pollutant} {day}")
                place_count += 1
    require((station_count, place_count) == (131005, 76360), "Unexpected coverage")
    print(f"Verified {station_count} station values and {place_count} place values and counts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    verify(args.archive, args.data)
