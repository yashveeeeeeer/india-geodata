"""Recover mechanism locations and join the two polarity symbols per origin."""
import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh

from layers import country, csv, export, inputs


def build(source, out):
    data = pq.read_table(source / "raw-focal-mechanisms.parquet").drop(
        ["geometry", "bbox"]
    ).to_pandas()
    data.insert(0, "source_row", data.index + 1)
    # The two polygons draw a symbol. Neither represents a rupture footprint.
    key = ["yr", "mo", "dt", "hr", "mn", "sec"]
    pairs = data.groupby(key)
    assert len(data) == 4994 and data.id.is_unique and pairs.size().eq(2).all()
    assert set(data.pola) == {"P", "T"} and pairs.pola.nunique().eq(2).all()
    shared = data.drop(columns=["source_row", "id", "gid", "pola"])
    assert shared.duplicated(keep=False).all()
    part = data.set_index(key)
    first = part.loc[part.pola == "P"].copy()
    first["other_row"] = part.loc[part.pola == "T", "source_row"]
    points = gpd.points_from_xy(first.long_.astype(float), first.lat.astype(float))
    first["in_outline"] = sh.contains(country(), points)
    first = first.reset_index()
    csv(out, "focal-mechanisms-index", first[["source_row", "other_row", "in_outline"]])
    f = first.loc[first.in_outline].copy()
    assert len(f) == 127
    date = pd.to_datetime(dict(year=f.yr.astype(float).astype(int), month=f.mo.astype(float).astype(int),
                               day=f['dt'].astype(float).astype(int)))
    # The original time scale is unspecified. Preserve fractional seconds.
    seconds = f.sec.astype(float)
    assert seconds.between(0, 60, inclusive="left").all()
    f["date"] = date.dt.strftime("%Y-%m-%d")
    f["hour"] = f.hr.astype(float).astype(int)
    f["minute"] = f.mn.astype(float).astype(int)
    f["second"] = seconds
    assert f.hour.between(0, 23).all() and f.minute.between(0, 59).all()
    for name, low, high in [("strike", 0, 360), ("dip", 0, 90), ("rake", -180, 180),
                            ("depth_km", 0, 700), ("magnitude", 0, 10)]:
        f[name] = f[name].astype(float)
        assert f[name].between(low, high).all()
    cols = ["source_row", "other_row", "src", "date", "hour", "minute", "second",
            "depth_km", "magnitude", "strike", "dip", "rake", "fault_type"]
    result = gpd.GeoDataFrame(f[cols], geometry=points[first.in_outline.to_numpy()], crs=4326)
    export(out, "focal-mechanisms", result)


if __name__ == "__main__":
    build(*inputs("environment/focal-mechanisms"))
