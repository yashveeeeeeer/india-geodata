"""Check mapped areas and retain a row index for the archived source."""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, export, polygons, read_layer


def areas(source, stem, fields, count, repairs):
    frame = read_layer(source / f"raw-{stem}.parquet", list(fields)).rename(columns=fields)
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    for col in fields.values():
        if pd.api.types.is_string_dtype(frame[col].dtype):
            frame[col] = frame[col].astype("string").str.strip().replace("", pd.NA)
    before = frame.to_crs(6933).area
    frame = polygons(frame)
    assert len(frame) == count and frame.repaired.sum() == repairs
    assert not frame.geometry.normalize().duplicated().any()
    frame.geometry = gpd.GeoSeries(
        [sh.multipolygons([g]) if g.geom_type == "Polygon" else g for g in frame.geometry],
        index=frame.index, crs=4326,
    )
    after = frame.to_crs(6933).area
    assert after.gt(0).all() and np.allclose(before, after, rtol=1e-6, atol=0)
    frame["area_m2"] = after
    frame["map_status"] = np.where(sh.intersects(country(), frame.geometry.values),
                                   "mapped", "outside_outline")
    return frame


def overlaps(frame):
    """Return row pairs sharing more than a square metre, ignoring touching edges."""
    geometry = frame.to_crs(6933).geometry.to_numpy()
    left, right = sh.STRtree(geometry).query(geometry, predicate="intersects")
    take = left < right
    left, right = left[take], right[take]
    area = sh.area(sh.intersection(geometry[left], geometry[right]))
    return left[area > 1], right[area > 1]


def publish(out, stem, frame):
    mapped = frame.map_status.eq("mapped")
    frame.loc[~mapped, "area_m2"] = np.nan
    export(out, stem, frame.loc[mapped].drop(columns="map_status"))
    csv(out, stem + "-records", frame.drop(columns="geometry"))
