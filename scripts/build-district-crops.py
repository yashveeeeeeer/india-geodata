"""Separate DES total rows and link district codes to the LGD reference layer."""
import argparse
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

from india_release import digest, gis, manifest, table


def build(source, out):
    path = source / "crop-wise-area-production-yield.csv"
    lgd = source / "LGD_Districts.parquet"
    if (digest(path) != "b2cc1ed1830fa88a4473ed48177732dd61dbe7a1b41c906a16fc6a44e12f9a60"
            or digest(lgd) != "c205da56ce0538b33b2f66838a4032cef79be7585543686892c8a85a5d21aebc"):
        raise ValueError("Review crop and boundary editions")
    out.mkdir(parents=True, exist_ok=True)
    rows = pd.read_csv(path, dtype=str, keep_default_na=False)
    key = ["state_code", "district_code"]
    if (len(rows) != 455359 or not rows.id.is_unique or rows.crop_name.nunique() != 115
            or rows.year.nunique() != 26):
        raise ValueError("Unexpected crop table")
    rows["missing_production"] = rows.production.eq("")
    rows["season_total"] = rows.season.eq("Total")
    # Preserve the source yield column, including zero placeholders.
    rows["yield_if_reported"] = rows["yield"].mask(rows.missing_production, "")
    entries = rows.groupby(key).agg(first_year=("year", "min"), last_year=("year", "max"),
                                      observations=("id", "size"), crop_names=("crop_name", "nunique"),
                                      total_rows=("season_total", "sum"),
                                      missing_production=("missing_production", "sum")).reset_index()
    boundaries = gpd.read_parquet(lgd).to_crs(4326)[["stname", "dtname", "state_lgd", "dist_lgd", "geometry"]]
    for src, target in zip(["state_lgd", "dist_lgd"], key):
        boundaries[target] = pd.to_numeric(boundaries.pop(src)).astype("Int64").astype(str)
    # Two reference polygons have no district code. Neither has a crop record.
    boundaries = boundaries.loc[boundaries.district_code.ne("0")]
    mapped = boundaries.merge(entries, on=key, validate="one_to_one")
    mapped["geometry_repaired"] = ~mapped.is_valid
    mapped.geometry = mapped.geometry.make_valid()
    if len(mapped) != len(entries) or len(mapped) != 740 or mapped.observations.sum() != len(rows):
        raise ValueError("Review LGD joins")
    total = rows.pop("season_total")
    table(out / "crop-seasons.csv", rows[~total])
    table(out / "crop-totals.csv", rows[total])
    table(out / "district-coverage.csv", mapped.drop(columns="geometry"))
    gis(out / "district-coverage.gpkg", mapped)
    with zipfile.ZipFile(out / "des-source.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(path, path.name)
    manifest(out, [path, lgd], dict(rows=len(rows), years=rows.year.nunique(), crops=rows.crop_name.nunique(),
             districts=len(mapped), totals=int(total.sum()), seasonal=int((~total).sum()),
             missing_production=int(rows.missing_production.sum()), repairs=int(mapped.geometry_repaired.sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
