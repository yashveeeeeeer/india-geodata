"""Extract Indian Speedtest tiles and compute district medians by connection type."""
import geopandas as gpd
import pandas as pd
import pyarrow.dataset as ds
import shapely as geom

from layers import country, csv, districts, export, inputs, locate


def build(source, out):
    areas = districts(source)
    boundary = country()
    results = []
    for mode, expected in [("mobile", (442831, 441269, 737)), ("fixed", (292870, 291362, 713))]:
        # Use the unrounded centre of the WKT footprint for both selections.
        data = ds.dataset(source / f"raw-{mode}-world-2026-q3.parquet", format="parquet")
        x, y = ds.field("tile_x"), ds.field("tile_y")
        table = data.to_table(filter=(x > 67) & (x < 99) & (y > 5) & (y < 39)).to_pandas()
        shapes = geom.from_wkt(table.pop("tile").to_numpy())
        points = geom.centroid(shapes)
        inside = geom.contains(boundary, points)
        frame = gpd.GeoDataFrame(table.loc[inside].copy(), geometry=shapes[inside], crs=4326)
        assert frame.quadkey.is_unique and frame.quadkey.str.fullmatch("[0-3]{16}").all()
        assert (frame[["tests", "devices", "avg_d_kbps"]] > 0).all().all()
        assert frame.avg_u_kbps.ge(0).all() and frame.avg_lat_ms.ge(0).all()
        frame["quarter"] = "2026-Q3"
        frame["connection"] = mode
        frame["key"] = locate(points[inside], areas)
        frame["state_lgd"] = (frame.key // 10000).where(frame.key > 0).astype("Int32")
        frame["dist_lgd"] = (frame.key % 10000).where(frame.key > 0).astype("Int32")
        matched = frame.loc[frame.key > 0]
        grouped = matched.groupby("key").agg(
            tiles=("quadkey", "size"), tests=("tests", "sum"),
            down_mbps=("avg_d_kbps", "median"), up_mbps=("avg_u_kbps", "median"),
            latency_ms=("avg_lat_ms", "median"))
        assert (len(frame), len(matched), (grouped.tiles >= 25).sum()) == expected
        grouped[["down_mbps", "up_mbps"]] /= 1000
        grouped.loc[grouped.tiles < 25, ["down_mbps", "up_mbps", "latency_ms"]] = None
        summary = areas.drop(columns=["geometry", "repaired"]).join(grouped, on="key")
        summary["connection"] = mode
        summary["quarter"] = "2026-Q3"
        summary[["tiles", "tests"]] = summary[["tiles", "tests"]].fillna(0).astype("int64")
        results.append(summary.drop(columns="key"))
        export(out, mode + "-india-2026-q3", frame.drop(columns="key").sort_values("quadkey"))
    combined = pd.concat(results).sort_values(["state_lgd", "dist_lgd", "connection"])
    assert not combined.duplicated(["state_lgd", "dist_lgd", "quarter", "connection"]).any()
    csv(out, "district-speeds-2026-q3", combined)


if __name__ == "__main__":
    build(*inputs("infrastructure/internet-speeds"))
