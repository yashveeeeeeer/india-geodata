"""West Bengal AMRUT sewer features. Points and lines have different coverage."""
import numpy as np
import shapely as sh

from layers import csv, export, inputs, read_layer
from point_index import boundaries, finish, place, read_points, withhold


FIELDS = {"ULB_Code": "ulb_code", "Ward_No": "ward", "Sub_Class": "kind", "Locality": "locality"}
COUNTS = {
    "sewer-points": {"mapped": 6119, "repeated_id": 52, "shared_point": 7},
}


def features(source, stem, code):
    frame = read_points(source, stem, {**FIELDS, code: "feature_id"})
    assert frame.feature_id.notna().all() and frame.ward.gt(0).all()
    assert frame.drop(columns="source_row").drop_duplicates().feature_id.is_unique
    repeated = frame.feature_id.duplicated()
    shared = frame.loc[~repeated].geometry.normalize().duplicated(keep=False)
    return frame, repeated, shared.reindex(frame.index, fill_value=False)


def build(source, out):
    limits = boundaries(source)
    lines, repeated, shared = features(source, "sewer-lines", "SW_Line_ID")
    # The source uses NA for missing locality names.
    missing = lines.locality.eq("NA").fillna(False)
    assert missing.sum() == 545
    lines.loc[missing, "locality"] = None
    assert lines.loc[missing, "locality"].isna().all()
    assert lines.geom_type.eq("MultiLineString").all() and lines.is_valid.all()
    bengal = limits[2].loc[limits[2].key.eq(19)].geometry.union_all()
    sh.prepare(bengal)
    assert sh.covers(bengal, lines.geometry.values).all()
    assert sh.covers(limits[0], lines.geometry.values).all()
    lines["map_status"] = np.select(
        [repeated, shared, ~lines.geometry.is_simple],
        ["repeated_id", "shared_geometry", "non_simple"], default="mapped",
    )
    mapped = lines.loc[lines.map_status.eq("mapped")].drop(columns="map_status")
    assert len(lines) == 14199 and len(mapped) == 14009 and mapped.ulb_code.nunique() == 15
    assert mapped.geometry.normalize().is_unique and not mapped.is_empty.any()
    export(out, "sewer-lines", mapped)
    csv(out, "sewer-lines-records", lines.drop(columns="geometry"))

    points, repeated, shared = features(source, "sewer-points", "SW_Pnt_ID")
    assert points.geom_type.eq("MultiPoint").all()
    assert (sh.get_num_geometries(points.geometry.values) == 1).all()
    points.geometry = sh.get_geometry(points.geometry.values, 0)
    sites = place(points, limits)
    withhold(sites, sites.state_lgd.ne(19), "state_mismatch")
    withhold(sites, repeated, "repeated_id")
    withhold(sites, shared, "shared_point")
    assert sites.loc[sites.map_status.eq("mapped")].geometry.is_unique
    finish(out, "sewer-points", sites, COUNTS["sewer-points"])


if __name__ == "__main__":
    build(*inputs("urban/bengal-sewers"))
