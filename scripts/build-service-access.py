"""District tables from HeiGIT's February 2026 India accessibility indicators."""
import argparse
import json
from pathlib import Path

import pandas as pd

from india_release import digest, manifest, table

# Source category, short column prefix, range units, divisor, districts, observations.
SERVICES = [
    ("education", "school", "DISTANCE", 1000, 722, 7024),
    ("hospitals", "hospital", "TIME", 60, 712, 7546),
    ("primary_healthcare", "primary", "TIME", 60, 249, 1739),
]


def extract(path, areas, service):
    category, prefix, kind, divisor, count, rows = service
    source = pd.read_csv(path, dtype={"id": str})
    df = source.loc[source.admin_level.eq("ADM2")].copy()
    if not (df.country.eq("IND") & df.category.eq(category) & df.range_type.eq(kind)).all():
        raise ValueError(f"Unexpected source type in {path}")
    if len(df) != rows or df.id.nunique() != count or df.duplicated(["id", "range"]).any():
        raise ValueError(f"Unexpected coverage for {category}")
    if not df.id.map(areas).equals(df.name):
        raise ValueError("District name or identifier differs from the 2021 edition")
    df = df.sort_values(["id", "range"])
    expected = range(5000, 50001, 5000) if kind == "DISTANCE" else range(600, 7201, 600)
    if set(df["range"]) != set(expected):
        raise ValueError("Check distance or time thresholds")
    shares = [c for c in df if c.endswith("_share") and "interval" not in c]
    if any(not df[c].between(0, 100).all() for c in shares):
        raise ValueError("Missing or invalid population percentage")
    if df.groupby("id")[["population", "population_share"]].diff().lt(0).any().any():
        raise ValueError("Cumulative access decreased at a larger threshold")
    unit = "km" if kind == "DISTANCE" else "min"
    df["range"] //= divisor
    index = df.pivot(index="id", columns="range", values="population_share")
    index.columns = [f"{prefix}_{n}{unit}_pct" for n in index.columns]
    df = df.drop(columns=["iso", "admin_level", "country", "range_type", "category"])
    df = df.rename(columns={"id": "shapeID", "range": "distance_km" if unit == "km" else "time_min"})
    return df, index


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    boundary = source / "ind-districts.geojson"
    if digest(boundary) != "1aee76dd861fb9e04102c0a6f05ff221e0aaf141c9a0fc5f0ebed9e9d96c3700":
        raise ValueError("Unexpected geoBoundaries snapshot")
    areas = {p["properties"]["shapeID"]: p["properties"]["shapeName"]
             for p in json.loads(boundary.read_text(encoding="utf-8"))["features"]}
    inputs = [boundary]
    names, indexes, stats = [], {}, {}
    for service in SERVICES:
        category, prefix = service[:2]
        path = source / f"IND_{category}_access_wide.csv"
        inputs.append(path)
        df, indexes[prefix] = extract(path, areas, service)
        names.append(df.set_index("shapeID").name)
        table(out / f"{prefix}-access.csv", df)
        stats[prefix] = {"districts": df.shapeID.nunique(), "records": len(df)}
    district = pd.concat(names).groupby(level=0).first()
    for label, services in [("school", ["school"]), ("health", ["hospital", "primary"])]:
        wide = pd.concat([indexes[s] for s in services], axis=1).sort_index()
        wide.index.name = "shapeID"
        wide.insert(0, "name", district.reindex(wide.index))
        table(out / f"{label}-district-shares.csv", wide.reset_index())
        stats[label + "_summary_rows"] = len(wide)
    manifest(out, inputs, stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
