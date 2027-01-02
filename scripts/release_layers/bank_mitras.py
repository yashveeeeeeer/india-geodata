"""Publish district counts only. The full input contains personal data."""
import hashlib

import numpy as np
import pandas as pd

from layers import csv, export, inputs, read_layer
from point_index import boundaries, place, withhold


def build(source, out):
    # This is a private input. Select only geography columns at read time.
    cols = ["stcode11", "dtcode11", "bk_m_lat", "bk_m_long"]
    original = source / "raw-bank-mitras.parquet"
    with original.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != "2ab97b768e7a5abfa7f6a8e518a5f56fbf7fb56aab7e85b1609739719159dfeb":
        raise ValueError("Unexpected source edition")
    f = read_layer(original, cols)
    assert len(f) == 1629663
    for name in ["stcode11", "dtcode11"]:
        assert f[name].dropna().str.fullmatch(r"[0-9 ]{0,3}").all()
    # Drop source order and release only the two reported geographic codes.
    f[cols[:2]].sort_values(cols[:2]).to_csv(
        out / "raw-bank-mitras-public-fields.csv", index=False, lineterminator="\n")
    lat = pd.to_numeric(f.pop("bk_m_lat"), errors="coerce")
    lon = pd.to_numeric(f.pop("bk_m_long"), errors="coerce")
    match = (f.geometry.y - lat).abs().le(1e-5) & (f.geometry.x - lon).abs().le(1e-5)
    boundary = boundaries(source)
    checked = place(f, boundary)
    withhold(checked, lat.isna() | lon.isna(), "no_coordinate_check")
    withhold(checked, ~match, "coordinate_mismatch")
    stated = pd.to_numeric(checked.stcode11.str.strip(), errors="coerce")
    withhold(checked, stated.isna() | stated.eq(0), "no_source_state")
    withhold(checked, stated.ne(checked.state_lgd), "state_mismatch")
    mapped = checked.map_status.eq("mapped")
    checked.loc[~mapped, ["state_lgd", "dist_lgd"]] = pd.NA
    # Count each coordinate once in its district, even across multiple banks.
    checked["site"] = 0
    checked.loc[mapped, "site"] = (~checked.loc[mapped].geometry.duplicated()).astype(int)
    checked["records"] = 1
    keys = ["map_status", "state_lgd", "dist_lgd"]
    index = checked.groupby(keys, dropna=False, as_index=False)[["records", "site"]].sum()
    index = index.rename(columns={"site": "positions"})
    index["positions"] = index.positions.astype("Int64")
    index.loc[index.map_status.ne("mapped"), "positions"] = pd.NA
    totals = index.loc[index.map_status.eq("mapped")].drop(columns="map_status")
    areas = boundary[1][["state_lgd", "dist_lgd", "stname", "dtname", "geometry"]]
    result = areas.merge(totals, on=keys[1:], validate="1:1")
    assert len(result) == len(totals) and int(result.records.sum()) == mapped.sum()
    assert index.records.sum() == len(f) and np.all(result.positions <= result.records)
    print(checked.map_status.value_counts(), len(result), result.positions.sum())
    csv(out, "bank-mitras-index", index)
    export(out, "bank-mitras", result)


if __name__ == "__main__":
    build(*inputs("economy/bank-mitras"))
