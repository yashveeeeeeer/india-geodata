"""Build a WGS84 point layer and a row index for a single source edition."""
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, locate, read_layer


def read_points(source, stem, fields):
    frame = read_layer(source / f"raw-{stem}.parquet", list(fields)).rename(columns=fields)
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    for name in fields.values():
        if pd.api.types.is_string_dtype(frame[name].dtype):
            frame[name] = frame[name].astype("string").str.strip().replace("", pd.NA)
    return frame


def boundaries(source):
    areas = districts(source)
    states = read_layer(source / "cleaned-SOI_States.parquet", ["State_LGD"])
    states["key"] = states.State_LGD.astype(int)
    return country(), areas, states


def place(frame, limits):
    """Accept a district only when both boundary sources agree on the state."""
    outline, areas, states = limits
    assert frame.index.equals(pd.RangeIndex(len(frame)))
    points = frame.geometry.to_numpy()
    assert frame.crs.to_epsg() == 4326 and frame.geom_type.dropna().eq("Point").all()
    district = locate(points, areas)
    state = locate(points, states)
    ref = areas.set_index("key")
    out = frame.copy()
    out["state_lgd"] = pd.array(state, dtype="Int64")
    out["dist_lgd"] = pd.array(district % 10000, dtype="Int64")
    out["state"] = pd.Series(district).map(ref.stname)
    out["district"] = pd.Series(district).map(ref.dtname)
    out["map_status"] = np.select(
        [~sh.is_valid(points) | sh.is_empty(points), ~sh.contains(outline, points),
         district == 0, state == 0, state != district // 10000],
        ["invalid_point", "outside_outline", "district_unclear", "state_unclear", "boundary_mismatch"],
        default="mapped",
    )
    return out


def withhold(frame, mask, reason):
    frame.loc[frame.map_status.eq("mapped") & mask, "map_status"] = reason


def finish(out, stem, frame, expected):
    counts = frame.map_status.value_counts().to_dict()
    if counts != expected:
        raise ValueError(f"Review {stem} location counts {counts}")
    mapped = frame.map_status.eq("mapped")
    frame.loc[~mapped, ["state_lgd", "dist_lgd", "state", "district"]] = pd.NA
    index = frame.drop(columns="geometry").copy()
    index["longitude"] = frame.geometry.x.where(mapped)
    index["latitude"] = frame.geometry.y.where(mapped)
    assert frame.source_row.is_unique and index.loc[mapped].dist_lgd.gt(0).all()
    export(out, stem, frame.loc[mapped].drop(columns="map_status"))
    csv(out, stem + "-index", index)
