"""Keep OPHI's India snapshot and comparable survey series separate."""
import argparse
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

from india_release import digest, gis, manifest, table

INPUTS = {
    "ind_mpi.csv": "2113ef98f0469c20480af6e61b96930ca74066a5e21e4770b7db1626bf3b240c",
    "ind_mpi_trends.csv": "03048b537fe9952781c88fdccb0b37306200f1293c42873ebd163bfeeae92ba2",
    "LGD_States.parquet": "68f2c83096077de5290dc3762b852a0dc7d267e79de4a18aabbe93677fdeb417",
}
NAMES = {"Andaman & Nicobar Islands": "ANDAMAN & NICOBAR",
         "Dadra & Nagar Haveli and Daman & Diu": "DADRA,NAGAR HAVELI,DAMAN & DIU"}


def indicators(path):
    df = pd.read_csv(path)
    if not df["Country ISO3"].eq("IND").all() or df["Admin 1 PCode"].notna().any():
        raise ValueError("Check source geographies")
    result = df.rename(columns={
        "Admin 1 Name": "region", "MPI": "mpi", "Headcount Ratio": "headcount_pct",
        "Intensity of Deprivation": "intensity_pct", "Vulnerable to Poverty": "vulnerable_pct",
        "In Severe Poverty": "severe_pct", "Survey": "survey",
    }).drop(columns=["Country ISO3", "Admin 1 PCode", "Start Date", "End Date"])
    result["start_year"] = df["Start Date"].str[:4].astype(int)
    result["end_year"] = df["End Date"].str[:4].astype(int)
    result["level"] = result.region.isna().map({True: "national", False: "subnational"})
    result["region"] = result.region.fillna("India")
    derived = result.headcount_pct * result.intensity_pct / 10000
    if (result.duplicated(["region", "start_year"]).any() or result.isna().any().any()
            or (result.mpi - derived).abs().max() > 0.0006):
        raise ValueError("Check survey rows or MPI rounding")
    return result


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    files = [source / name for name in INPUTS]
    if any(digest(p) != INPUTS[p.name] for p in files):
        raise ValueError("Check release dates, indicators and region names before updating")
    snapshot, trends = map(indicators, files[:2])
    if (len(snapshot) != 37 or trends.groupby("start_year").size().to_dict()
            != {2005: 30, 2015: 30, 2019: 30} or not trends.groupby("region").size().eq(3).all()):
        raise ValueError("Unexpected survey coverage")
    states = gpd.read_parquet(files[2]).to_crs(4326)[["STNAME", "State_LGD", "geometry"]]
    states["state_lgd"] = states.pop("State_LGD").astype(str).str.zfill(2)
    states["geometry_repaired"] = ~states.is_valid
    states.geometry = states.geometry.make_valid()
    current = snapshot[snapshot.level.eq("subnational")].copy()
    current["STNAME"] = current.region.replace(NAMES).str.upper()
    mapped = states.merge(current, on="STNAME", validate="one_to_one")
    if len(mapped) != 36 or not mapped.state_lgd.is_unique:
        raise ValueError("Incomplete crosswalk")
    snapshot = snapshot.merge(mapped[["region", "state_lgd"]], how="left", on="region", validate="one_to_one")
    table(out / "global-mpi-2019-2021.csv", snapshot)
    table(out / "global-mpi-trends.csv", trends)
    gis(out / "global-mpi-2019-2021.gpkg", mapped)
    gis(out / "global-mpi-2019-2021.geojson.zip", mapped)
    with zipfile.ZipFile(out / "ophi-source.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files[:2]:
            z.write(f, f.name)
    manifest(out, files, dict(snapshot=len(snapshot), mapped=len(mapped), trends=len(trends),
                              repaired=states.loc[states.geometry_repaired, "STNAME"].tolist()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
