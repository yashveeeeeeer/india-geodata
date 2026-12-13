"""Extract NOAA India observations and their linked global tsunami source events."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from india_release import gis, manifest, points, table


def pages(folder, prefix):
    paths = []
    records = []
    page = 1
    while True:
        path = folder / f"{prefix}-{page}.json"
        paths.append(path)
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc["page"] != page:
            raise ValueError(f"Wrong page in {path.name}")
        records.extend(doc["items"])
        if page == doc["totalPages"]:
            break
        page += 1
    df = pd.DataFrame(records).convert_dtypes()
    if len(df) != doc["totalItems"] or df.id.isna().any() or not df.id.is_unique:
        raise ValueError(f"Incomplete or duplicate {prefix} pages")
    return df, paths


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    runups, inputs = pages(source, "runups")
    events, pages_used = pages(source, "events")
    if not (runups.country.eq("INDIA") & runups.publish).all() or len(runups) != 387:
        raise ValueError("Expected the India-filtered December 2026 edition")
    linked = events.loc[events.id.isin(runups.tsunamiEventId)].copy()
    linked = linked.sort_values(["year", "id"]).set_index("id")
    if len(linked) != 26 or not linked.publish.all():
        raise ValueError("Unexpected linked events")
    for local, parent in [("year", "year"), ("month", "month"), ("day", "day"),
                          ("earthquakeEventId", "earthquakeEventId"),
                          ("sourceEventValidity", "eventValidity")]:
        if not runups[local].fillna(-999).eq(runups.tsunamiEventId.map(linked[parent]).fillna(-999)).all():
            raise ValueError(f"Event mismatch in {local}")
    runups = runups.sort_values(["year", "tsunamiEventId", "id"])
    obs = runups[["id", "tsunamiEventId", "earthquakeEventId", "sourceEventValidity", "doubtful",
                  "year", "month", "day", "locationName", "area", "latitude", "longitude",
                  "typeMeasurementId", "runupHt", "runupHoriz", "arrDay", "arrHour", "arrMin",
                  "travHours", "travMins"]].rename(columns={"id": "observation_id", "runupHt": "water_height_m",
                                                           "runupHoriz": "inundation_m"})
    obs["has_coordinates"] = obs[["latitude", "longitude"]].notna().all(axis=1)
    obs["validity4_flag_n"] = obs.sourceEventValidity.eq(4) & obs.doubtful.eq("n")
    located = obs.loc[obs.has_coordinates].copy()
    if not (located.latitude.between(-90, 90) & located.longitude.between(-180, 180)).all():
        raise ValueError("Invalid observation coordinates")
    # The source event can be outside India. Never replace a missing observation with its epicentre.
    summary = linked[["year", "month", "day", "country", "locationName", "latitude", "longitude",
                      "eventValidity", "causeCode", "earthquakeEventId", "volcanoEventId", "eqMagnitude"]].copy()
    counts = obs.groupby("tsunamiEventId").agg(india_records=("observation_id", "size"),
                                               located=("has_coordinates", "sum"),
                                               with_height=("water_height_m", "count"),
                                               with_distance=("inundation_m", "count"))
    summary = summary.join(counts).rename_axis("tsunamiEventId").reset_index()
    if summary.india_records.sum() != len(obs) or len(located) != 376:
        raise ValueError("Check observation coverage")
    table(out / "tsunami-events.csv", summary)
    table(out / "tsunami-observations.csv", obs)
    gis(out / "tsunami-observations.gpkg", points(located))
    gis(out / "tsunami-observations.geojson.zip", points(located))
    with ZipFile(out / "noaa-source-pages.zip", "w", ZIP_DEFLATED) as archive:
        for path in inputs + pages_used:
            archive.write(path, path.name)
    manifest(out, inputs + pages_used, dict(records=len(obs), located=len(located), events=len(summary),
             with_height=int(obs.water_height_m.count()), with_distance=int(obs.inundation_m.count()),
             located_validity4_flag_n=int(located.validity4_flag_n.sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
