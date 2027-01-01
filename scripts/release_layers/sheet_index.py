"""Flatten a pinned STAC index into sheet footprints and a coordinate lookup."""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely as sh

from layers import csv, export, read_layer


def sheets(source, stem, series, count, scale):
    raw = read_layer(source / f"raw-{stem}.parquet",
                     ["collection", "id", "assets", "iomaps:source_properties"])
    assert len(raw) == count and raw.collection.eq(series).all() and raw.id.is_unique
    assert raw.is_valid.all() and not raw.is_empty.any() and raw.id.notna().all()
    assert raw.geom_type.isin(["Polygon", "MultiPolygon"]).all()
    props = pd.DataFrame(raw["iomaps:source_properties"].tolist())
    tiles = raw.assets.map(lambda item: item.get("cog", item.get("data"))["href"])
    scans = raw.assets.map(lambda item: item["original"]["href"])
    prefix = "https://github.com/ramSeraph/india_topo_maps/releases/download/"
    assert tiles.is_unique and tiles.str.startswith(prefix).all() and scans.str.startswith(prefix).all()
    frame = gpd.GeoDataFrame({
        "source_row": np.arange(1, count + 1), "series": series, "item_id": raw.id,
        "scale_denominator": scale, "raster_url": tiles, "scan_url": scans,
    }, geometry=[sh.multipolygons([g]) if g.geom_type == "Polygon" else g for g in raw.geometry],
        crs=4326)
    assert sh.equals(frame.geometry.values, raw.geometry.values).all()
    return frame, props


def publish(out, stem, frame):
    bounds = frame.bounds.rename(columns={"minx": "west", "miny": "south",
                                          "maxx": "east", "maxy": "north"})
    assert bounds.west.ge(60).all() and bounds.east.le(100).all()
    assert bounds.south.ge(5).all() and bounds.north.le(40).all()
    index = frame.drop(columns="geometry").join(bounds)
    export(out, stem, frame)
    csv(out, stem + "-lookup", index)
