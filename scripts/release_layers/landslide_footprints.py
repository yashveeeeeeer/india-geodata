"""Index three landslide inventories by mapped footprint, independent of event IDs."""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, export, inputs, polygons, read_layer


def build(source, out):
    sets = {"Bhuvan": "Bhuvan_Landslides", "NDEM": "NDEM_Landslides",
            "NGDR": "NGDR_Landslide_Polygons"}
    frames = []
    for inventory, filename in sets.items():
        frame = read_layer(source / f"raw-{filename}.parquet", ["id"])
        frame["inventory"] = inventory
        frame["source_row"] = frame.index + 1
        frame["id"] = frame.id.astype("string")
        frames.append(frame)
    full = pd.concat(frames, ignore_index=True)
    assert len(full) == 202968
    index = full.drop(columns="geometry").copy()
    index["status"] = "not_polygon"
    polygon = full.geom_type.isin(["Polygon", "MultiPolygon"])
    index.loc[polygon, "status"] = "geometry_unclear"
    frame = polygons(full.loc[polygon])
    assert frame.to_crs(6933).area.gt(0).all()
    index.loc[frame.index, "status"] = "outside_outline"
    outline = country()
    frame = frame.loc[sh.intersects(outline, frame.geometry.to_numpy())].copy()
    # Ignore ring orientation and part order when comparing polygon copies.
    single = frame.geom_type.eq("Polygon")
    frame.loc[single, "geometry"] = sh.multipolygons(frame.loc[single].geometry.to_numpy()[:, None])
    key = frame.geometry.normalize().to_wkb()
    frame["footprint"] = pd.factorize(key, sort=False)[0] + 1
    index["footprint"] = frame.footprint.reindex(index.index).astype("Int64")
    index["repaired"] = frame.repaired.reindex(index.index).astype("boolean")
    index.loc[frame.index, "status"] = "mapped"
    first = frame.drop_duplicates("footprint").copy()
    groups = frame.groupby("footprint")
    first["record_count"] = first.footprint.map(groups.size())
    first["source_count"] = first.footprint.map(groups.inventory.nunique())
    first["crosses_outline"] = ~sh.covers(outline, first.geometry.to_numpy())
    first["area_m2"] = first.to_crs(6933).area.where(~first.crosses_outline)
    print(index.status.value_counts().to_dict(), len(first), first.crosses_outline.sum())
    csv(out, "landslide-footprints-index", index)
    export(out, "landslide-footprints", first.drop(columns=["id", "inventory", "source_row", "repaired"]))


if __name__ == "__main__":
    build(*inputs("environment/landslide-footprints"))
