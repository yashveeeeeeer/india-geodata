"""Extract WRI's 2021 release without folding co-located facilities together."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import shapely

from india_release import digest, district_join, gis, manifest, outline, points, table


def build(source, out):
    if digest(source) != "59f3e57312a85eec3c281608e5f3c8f993d8fdad5dde179430dca42f2ac6ce99":
        raise ValueError("Expected the original WRI v1.3.0 ZIP")
    with ZipFile(source) as z, z.open("global_power_plant_database.csv") as stream:
        world = pd.read_csv(stream, low_memory=False, keep_default_na=False, na_values=[""])
    records = world.loc[world.country == "IND"].copy().reset_index(drop=True)
    if len(records) != 1589 or records.gppd_idnr.nunique() != len(records):
        raise ValueError("India ID check failed")
    if records[["capacity_mw", "longitude", "latitude"]].isna().any().any():
        raise ValueError("Missing capacity or coordinate")
    records["inside_outline"] = shapely.intersects_xy(outline(), records.longitude, records.latitude)
    plants = district_join(points(records))
    if len(plants) != len(records) or plants.inside_outline.sum() != 1584:
        raise ValueError("Spatial audit failed")
    out.mkdir(exist_ok=True, parents=True)
    table(out / "wri-india.csv", plants.drop(columns="geometry"))
    for ext in ["gpkg", "geojson.zip", "parquet"]:
        gis(out / f"wri-india.{ext}", plants)
    mix = plants.groupby("primary_fuel").agg(plants=("gppd_idnr", "size"),
                                            capacity_mw=("capacity_mw", "sum"))
    table(out / "wri-fuel-summary.csv", mix.round(4).reset_index())
    manifest(out, [source], {"plants": len(plants), "inside_outline": int(plants.inside_outline.sum()),
                             "assigned_2011": int(plants.district_id.notna().sum()),
                             "fuels": mix.plants.to_dict()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.source, args.out)
