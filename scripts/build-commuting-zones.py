"""Clip March 2023 commuting zones and measure overlap with 2011 districts."""
import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from india_release import digest, districts, gis, manifest, outline, table


def build(source, out):
    path = source / "data-for-good-at-meta-commuting-zones-march-2023.csv"
    if digest(path) != "b8c145526c98099650929ccd2ae6d49d15b69ee1726fb3034abaff725d51bd7e":
        raise ValueError("Check source edition")
    out.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(path)
    data = data.loc[data.country.eq("India")].sort_values("fbcz_id_num").reset_index(drop=True)
    geom = gpd.GeoSeries.from_wkt(data.geography, crs=4326)
    if len(data) != 164 or not data.fbcz_id.is_unique or not geom.is_valid.all():
        raise ValueError("Check zone identifiers and geometries")
    boundary = outline()
    fields = ["fbcz_id", "fbcz_id_num", "name", "cz_gen_ds"]
    zones = gpd.GeoDataFrame(data[fields].copy(), geometry=geom, crs=4326)
    zones["source_km2"] = zones.to_crs(6933).area / 1e6
    zones["clipped"] = ~zones.within(boundary)
    zones.geometry = zones.intersection(boundary)
    equal = zones.to_crs(6933)
    zones["india_km2"] = equal.area / 1e6
    if not zones.india_km2.gt(0).all() or abs(equal.area.sum() - equal.union_all().area) > 1:
        raise ValueError("Unexpected gaps in identifiers or overlapping zones")
    zones[["source_km2", "india_km2"]] = zones[["source_km2", "india_km2"]].round(6)
    census = districts()
    census.geometry = census.intersection(boundary)
    census = census.to_crs(6933)
    census["district_km2"] = census.area / 1e6
    parts = gpd.overlay(census, equal[["fbcz_id", "geometry"]], how="intersection",
                        keep_geom_type=True)
    parts["overlap_km2"] = parts.area / 1e6
    parts["district_pct"] = 100 * parts.overlap_km2 / parts.district_km2
    parts = parts.drop(columns="geometry").sort_values(["district_id", "fbcz_id"])
    if (parts.duplicated(["district_id", "fbcz_id"]).any()
            or parts.groupby("district_id").district_pct.sum().max() > 100.00001):
        raise ValueError("Check overlap areas")
    table(out / "district-overlap.csv", parts.round(9))
    table(out / "commuting-zones.csv", zones.drop(columns="geometry"))
    gis(out / "commuting-zones.gpkg", zones)
    gis(out / "commuting-zones.geojson.zip", zones)
    area = gpd.GeoSeries([boundary], crs=4326).to_crs(6933).area.iloc[0]
    manifest(out, [path], dict(zones=len(zones), clipped=int(zones.clipped.sum()),
             coverage_pct=round(100 * equal.area.sum() / area, 4), overlaps=len(parts),
             districts=parts.district_id.nunique()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
