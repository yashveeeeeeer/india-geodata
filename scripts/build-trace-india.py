"""Join three Climate TRACE series by source and year, keeping area estimates separate."""
import argparse
import ast
from pathlib import Path

import numpy as np
import pandas as pd
import shapely

from india_release import digest, district_join, gis, manifest, outline, points, table

INPUTS = {
    "ch4": "a4998c56360a04917ed98926711f40c8f9b988eb6f40bbb7a9961c23527b0b7e",
    "co2e_20yr": "e65464d6d4a17a7be09d0eb6fd94d9b8e6815a49c4ac8954681b621831bbfaa0",
    "pm2_5": "54ce7ee286cbcf48578ace0ed9c58e23a7fdb24530f5716d566384358a3904b3",
}
FIELDS = ["name", "sector", "subsector", "assetType", "sourceType", "centroid"]


def read_gas(path, gas):
    if digest(path) != INPUTS[gas]:
        raise ValueError(f"Review source period and schema before changing {path.name}")
    df = pd.read_csv(path, converters={"emissionsQuantity": float})
    if not (df.country.eq("IND") & df.gas.eq(gas)).all():
        raise ValueError(path)
    df = df.set_index(["id", "year"]).sort_index()
    if not df.index.is_unique:
        raise ValueError("Repeated source-year")
    if not np.isfinite(df.emissionsQuantity).all() or (df.emissionsQuantity < 0).any():
        raise ValueError("Invalid emissions quantity")
    return df


def build(source, out):
    out.mkdir(exist_ok=True, parents=True)
    paths = {gas: source / f"ind_{gas}_source.csv" for gas in INPUTS}
    series = {gas: read_gas(p, gas) for gas, p in paths.items()}
    data = series["ch4"][FIELDS].copy()
    for gas, frame in series.items():
        if not frame[FIELDS].equals(data[FIELDS]):
            raise ValueError(f"Inconsistent source or year for {gas}")
        data[gas + "_tonnes"] = frame.emissionsQuantity
    data = data.reset_index()
    if set(data.year) != {2024, 2025, 2026} or not data.groupby("id").size().eq(3).all():
        raise ValueError("Incomplete series")
    if data.groupby("id")[FIELDS].nunique(dropna=False).gt(1).any().any():
        raise ValueError("Source changed within series")
    loc = pd.DataFrame(data.pop("centroid").map(ast.literal_eval).tolist())
    if not loc.srid.eq(4326).all() or not (loc.longitude.between(-180, 180) &
                                           loc.latitude.between(-90, 90)).all():
        raise ValueError("Invalid WGS84 coordinates")
    data = data.join(loc[["longitude", "latitude"]])
    data["period_end"] = data.year.map({2024: "2024-12-31", 2025: "2025-12-31", 2026: "2026-09-30"})
    data["partial_year"] = data.year.eq(2026)
    point = data[data.sourceType.eq("point-source")].copy()
    area = data[data.sourceType.eq("gadm-aggregation")].copy()
    if (len(point), len(area), len(data)) != (10413, 6084, 16497):
        raise ValueError("Unexpected source types")
    # The coordinates of area estimates refer to reporting units, never individual sites.
    area = area.rename(columns={"latitude": "centroid_latitude", "longitude": "centroid_longitude"})
    table(out / "area-estimates.csv", area)
    sites = district_join(points(point.drop_duplicates("id")[["id", *FIELDS[:-1], "longitude", "latitude"]]))
    sites["inside_outline"] = shapely.intersects_xy(outline(), sites.longitude, sites.latitude)
    point = point.merge(sites[["id", "district_id", "district_2011", "state_2011", "inside_outline"]],
                        on="id", validate="many_to_one")
    table(out / "point-emissions.csv", point)
    # One feature per source for mapping. Separate columns for the partial 2026 period.
    gases = [g + "_tonnes" for g in INPUTS]
    wide = point.pivot(index="id", columns="year", values=gases)
    wide.columns = [f"{field}_{'2026_jan_sep' if year == 2026 else year}" for field, year in wide.columns]
    mapped = sites.join(wide, on="id", validate="one_to_one")
    gis(out / "emission-sources.gpkg", mapped)
    gis(out / "emission-sources.parquet", mapped)
    keys = ["district_id", "district_2011", "state_2011", "year", "period_end", "partial_year", "sector"]
    matched = point[point.district_id.notna()]
    summary = matched.groupby(keys, as_index=False).agg(sources=("id", "size"),
                                                        **{c: (c, "sum") for c in gases})
    np.testing.assert_allclose(summary[gases].sum(), matched[gases].sum(), rtol=1e-12)
    table(out / "district-sector.csv", summary)
    manifest(out, paths.values(), dict(point_sources=len(mapped), area_series=area.id.nunique(),
                                       point_rows=len(point), area_rows=len(area), district_rows=len(summary),
                                       within_outline=int(sites.inside_outline.sum()),
                                       assigned_district=int(sites.district_id.notna().sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
