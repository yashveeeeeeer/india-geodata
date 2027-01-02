"""Prepare the 1:250,000 NGDR lineament map without assigning earthquake activity."""
import numpy as np
import shapely as sh

from layers import country, csv, export, inputs, read_layer


def build(source, out):
    frame = read_layer(source / "raw-lineaments.parquet", ["gid", "l1descript", "l2descript"])
    frame = frame.rename(columns={"gid": "line_id", "l1descript": "family", "l2descript": "kind"})
    assert len(frame) == 35330 and frame.line_id.is_unique and frame.notna().all().all()
    assert frame.geometry.is_simple.all() and frame.is_valid.all() and not frame.is_empty.any()
    assert frame.kind.nunique() == 11 and frame.groupby("kind").family.nunique().eq(1).all()
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    frame["family"] = frame.family.str.lower()
    key = frame.geometry.normalize()
    groups = frame.groupby(key, sort=False)
    conflict = groups.kind.transform("nunique").gt(1)
    frame["map_status"] = np.select(
        [~sh.intersects(country(), frame.geometry.values), conflict, key.duplicated()],
        ["outside_outline", "conflicting_kind", "repeat"], default="mapped",
    )
    first = groups.source_row.transform("min")
    frame["map_row"] = first.astype("Int64").where(frame.map_status.isin(["repeat", "mapped"]))
    mapped = frame.loc[frame.map_status.eq("mapped")].copy()
    assert len(mapped) == 34937 and mapped.geometry.normalize().is_unique
    assert frame.map_row.dropna().isin(mapped.source_row).all()
    export(out, "lineaments", mapped.drop(columns="map_status"))
    csv(out, "lineaments-records", frame.drop(columns="geometry"))


if __name__ == "__main__":
    build(*inputs("environment/lineaments"))
