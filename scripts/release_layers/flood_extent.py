"""Prepare the NDEM aggregate inundation footprint for 1998 to 2022."""
import numpy as np
import shapely as sh

from layers import country, csv, export, inputs, read_layer


def build(source, out):
    frame = read_layer(source / "raw-flood-extent.parquet", ["id", "gridcode"])
    frame = frame.rename(columns={"id": "polygon_id"})
    assert len(frame) == 122388 and frame.polygon_id.is_unique
    assert frame.pop("gridcode").eq(1).all()
    assert frame.is_valid.all() and frame.geom_type.eq("MultiPolygon").all()
    assert not frame.is_empty.any() and frame.geometry.normalize().is_unique
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    outline = country()
    shapes = frame.geometry.to_numpy()
    touches = sh.intersects(outline, shapes)
    within = sh.covers(outline, shapes)
    assert touches.sum() == 122292 and within.sum() == 121881
    frame["extent"] = np.select([within, touches], ["inside", "crosses_outline"], default="outside")
    # Retain whole polygons for inspection. A crossing polygon cannot supply
    # an India-only area without choosing how to clip the source boundary.
    frame["area_m2"] = frame.to_crs(6933).area.where(within)
    assert frame.loc[within, "area_m2"].gt(0).all()
    export(out, "flood-extent", frame.loc[touches])
    csv(out, "flood-extent-records", frame.drop(columns="geometry"))


if __name__ == "__main__":
    build(*inputs("environment/flood-extent"))
