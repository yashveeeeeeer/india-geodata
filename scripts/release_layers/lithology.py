"""Extract unique 1:50,000 NGDR rock units from the eleven map styles."""
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh

from layers import country, csv, export, inputs, polygons


def units(path):
    groups = []
    keys = []
    offset = 0
    for batch in pq.ParquetFile(path).iter_batches(50000):
        records = batch.to_pandas().drop(columns="bbox")
        style = records.pop("id").str.extract(r"^lithology_gcs_ngdr(\d+)\.(\d+)$")
        assert style.notna().all().all()
        assert style[1].astype(int).eq(records.gid).all()
        keys.append(style.astype("int32"))
        records.index += offset
        offset += len(records)
        # Compare all substantive fields and the original WKB, including
        # copies that fall in different batches.
        groups.append(records.drop_duplicates())
    styles = pd.concat(keys, ignore_index=True)
    assert styles[0].between(1, 11).all() and not styles.duplicated().any()
    assert styles.groupby(1).size().eq(11).all()
    table = pd.concat(groups).drop_duplicates()
    return table[["gid", "toposheet_", "age", "lithologic", "formation", "geometry"]].copy()


def build(source, out):
    table = units(source / "raw-lithology.parquet")
    assert len(table) == 360622 and table.gid.is_unique
    table.columns = ["gid", "sheet", "geological_age", "rock_type", "formation", "geometry"]
    for field in ["sheet", "geological_age", "rock_type", "formation"]:
        table[field] = table[field].str.strip().replace(
            ["", "-", "N/A", "NA", "NULL", "NIL", "None", "null"], pd.NA)
    table["source_row"] = table.index + 1
    frame = gpd.GeoDataFrame(table.drop(columns="geometry"),
                             geometry=sh.from_wkb(table.geometry.to_numpy()), crs=4326)
    index = frame.drop(columns="geometry").copy()
    index["status"] = "geometry_unclear"
    verified = polygons(frame)
    key = verified.geometry.normalize().to_wkb()
    # Two sheets may assign different rock units to the same footprint.
    count = verified.groupby(key)[["rock_type", "geological_age", "formation"]].nunique(dropna=False)
    conflict = key.isin(count.index[count.max(axis=1) > 1])
    index.loc[verified.index, "status"] = "repeated_footprint"
    index.loc[verified.index[conflict], "status"] = "conflicting_classes"
    index.loc[verified.index[verified.rock_type.isna()], "status"] = "missing_rock_type"
    verified = verified.loc[~conflict & ~key.duplicated() & verified.rock_type.notna()].copy()
    outline = country()
    index.loc[verified.index, "status"] = "outside_outline"
    selected = verified.loc[sh.intersects(outline, verified.geometry.to_numpy())].copy()
    selected["crosses_outline"] = ~sh.covers(outline, selected.geometry.to_numpy())
    index.loc[selected.index, "status"] = "mapped"
    print(index.status.value_counts(), selected.crosses_outline.sum())
    csv(out, "lithology-index", index)
    export(out, "lithology", selected)


if __name__ == "__main__":
    build(*inputs("environment/lithology"))
