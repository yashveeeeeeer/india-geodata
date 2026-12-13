"""Build dated India downloads from FIRMS VIIRS archive and near-real-time files."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import numpy as np
import pandas as pd
import shapely

from india_release import districts, gis, manifest, outline, points, table


class Geography:
    def __init__(self):
        self.country = outline()
        self.districts = districts().sort_values("district_id").reset_index(drop=True)
        self.regions = self.districts.geometry.to_numpy()
        shapely.prepare(self.regions)
        self.tree = shapely.STRtree(self.regions)

    def locate(self, df):
        keep = shapely.intersects_xy(self.country, df.longitude.to_numpy(), df.latitude.to_numpy())
        frame = df.loc[keep].reset_index(drop=True)
        geometry = shapely.points(frame.longitude.to_numpy(), frame.latitude.to_numpy())
        i, j = self.tree.query(geometry)
        hit = shapely.intersects(self.regions[j], geometry[i])
        i, j = i[hit], j[hit]
        unique = np.bincount(i, minlength=len(frame))[i] == 1
        frame["district_id"] = self.districts.district_id.iloc[j[unique]].set_axis(i[unique])
        return frame


def read(path, satellite, first, last):
    data = pd.read_csv(path, dtype={"acq_time": str, "version": str})
    if data.empty or not data.satellite.eq(satellite).all() or data.duplicated().any():
        raise ValueError(f"Empty, duplicated or unexpected satellite rows in {path.name}")
    if not data.acq_date.between(first, last).all():
        raise ValueError(f"Observation outside reporting period in {path.name}")
    data.acq_time = data.acq_time.str.zfill(4)
    data["acquired_utc"] = pd.to_datetime(data.acq_date + data.acq_time, format="%Y-%m-%d%H%M", utc=True)
    data["confidence"] = data.confidence.replace({"l": "low", "n": "nominal", "h": "high"})
    if not (data.confidence.isin(["low", "nominal", "high"]) & data.daynight.isin(["D", "N"]) &
            data.latitude.between(-90, 90) & data.longitude.between(-180, 180) &
            np.isfinite(data.frp) & data.acquired_utc.notna()).all():
        raise ValueError(f"Invalid detection in {path.name}")
    # Retain detections with negative fire radiative power, but exclude those measurements.
    data["negative_frp"] = data.frp.lt(0)
    data.loc[data.negative_frp, "frp"] = np.nan
    # Distinct pixels can have the same rounded coordinates and observation minute.
    data.insert(0, "source_row", np.arange(1, len(data) + 1, dtype="int32"))
    return data


def totals(data, by):
    grouped = data.assign(high=data.confidence.eq("high"), low=data.confidence.eq("low"),
                          night=data.daynight.eq("N")).groupby(by, as_index=False, dropna=False)
    result = grouped.agg(detections=("source_row", "size"), high_confidence=("high", "sum"),
                         low_confidence=("low", "sum"), night_detections=("night", "sum"))
    if result.detections.sum() != len(data):
        raise ValueError("Unreconciled detection counts")
    return result


def build(source, work, out):
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    geo = Geography()
    sources, monthly = [], []
    audit = []
    with ZipFile(out / "viirs-snpp-2012-2025.zip", "w", ZIP_STORED) as archive:
        for year in range(2012, 2026):
            path = source / f"viirs-snpp_{year}_India.csv"
            sources.append(path)
            raw = read(path, "N", f"{year}-01-01", f"{year}-12-31")
            if not (raw.instrument.eq("VIIRS") & raw.version.eq("2") & raw.type.isin([0, 1, 2, 3])).all():
                raise ValueError("Check the archive edition")
            df = geo.locate(raw)
            df["month"] = df.acq_date.str[:7]
            monthly.append(totals(df, ["month", "district_id", "type"]))
            part = work / f"snpp-{year}.parquet"
            gis(part, points(df))
            archive.write(part, part.name)
            audit.append(dict(year=year, first_date=raw.acq_date.min(), last_date=raw.acq_date.max(),
                              source_rows=len(raw), in_outline=len(df),
                              negative_frp=int(df.negative_frp.sum()),
                              unassigned=int(df.district_id.isna().sum())))
            print(audit[-1], flush=True)
            del raw, df
    table(out / "archive-coverage.csv", pd.DataFrame(audit))
    lookup = geo.districts.drop(columns="geometry")
    summary = pd.concat(monthly, ignore_index=True).merge(lookup, how="left", validate="many_to_one")
    table(out / "district-month.csv", summary)
    recent = []
    for num in (1, 2):
        path = source / f"J{num}_VIIRS_C2_South_Asia_7d.csv"
        sources.append(path)
        df = read(path, f"N{19 + num}", "2026-12-06", "2026-12-12")
        if df.acq_date.nunique() != 7 or not df.version.eq("2.0NRT").all():
            raise ValueError("Check the seven-day snapshot")
        recent.append(geo.locate(df))
    week = pd.concat(recent, ignore_index=True).sort_values(["acquired_utc", "satellite", "source_row"])
    if len(week) != 20178:
        raise ValueError("The rolling source has changed. Use the published snapshot.")
    daily = totals(week, ["acq_date", "satellite", "district_id"])
    table(out / "district-day-2026-12-06-to-12.csv", daily.merge(lookup, how="left", validate="many_to_one"))
    week = week.merge(lookup, how="left", validate="many_to_one")
    table(out / "viirs-2026-12-06-to-12.csv", week)
    gis(out / "viirs-2026-12-06-to-12.gpkg", points(week))
    with ZipFile(out / "firms-source-csv.zip", "w", ZIP_DEFLATED, compresslevel=3) as archive:
        for path in sources:
            archive.write(path, path.name)
    manifest(out, sources, dict(archive_rows=sum(a["in_outline"] for a in audit),
             source_rows=sum(a["source_rows"] for a in audit), monthly_rows=len(summary),
             negative_frp=sum(a["negative_frp"] for a in audit),
             archive_unassigned=sum(a["unassigned"] for a in audit), recent_rows=len(week),
             recent_unassigned=int(week.district_id.isna().sum()), daily_rows=len(daily)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "work", "out"):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
