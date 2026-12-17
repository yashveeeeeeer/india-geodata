"""Sixth Minor Irrigation Census. Keep former-district counts off successor maps."""
import pandas as pd
import shapely as sh

from layers import csv, districts, export, inputs, read_layer


TYPES = ["dugwell", "shallow_tw", "medium_tw", "deep_tw"]
USE = ["in_use", "temp_not_in_use", "perm_not_in_use", "n_details_unknown"]
DEPTH = ["depth_0_20m", "depth_20_35m", "depth_35_70m", "depth_70_150m",
         "depth_150m_plus", "depth_unknown"]


def build(source, out):
    labels = ["state_lgd", "dist_lgd", "state", "district", "status", "census_districts",
              "n_census_blocks", "parent_dist_lgd", "parent_name", "split_year", "census_ref_year"]
    used = [name + "_in_use" for name in TYPES]
    fields = [*TYPES, "total", *used, *USE, *DEPTH]
    data = read_layer(source / "raw-irrigation-wells.parquet", labels + fields)
    assert len(data) == 785 and data.loc[data.dist_lgd.eq(0), "total"].isna().all()
    data = data.loc[data.dist_lgd.gt(0)].copy()
    assert len(data) == 783 and data.dist_lgd.is_unique and data.census_ref_year.eq("2017-18").all()
    for col in [*fields, "n_census_blocks", "parent_dist_lgd", "split_year"]:
        data[col] = data[col].astype("Int64")
    known = data.total.notna()
    assert data.loc[~known, fields].isna().all().all()
    sub = data.loc[known]
    assert len(sub) == 633 and sub.total.sum() == 21931924
    assert sub[TYPES + USE].notna().all().all() and sub[fields].min().min() >= 0
    assert sub[TYPES].sum(axis=1).eq(sub.total).all()
    assert sub[used].sum(axis=1).eq(sub.in_use).all()
    for key in TYPES:
        assert sub[key + "_in_use"].le(sub[key]).all()
    assert sub[USE].sum(axis=1).eq(sub.total).all()
    assert sub.n_details_unknown.sum() == 33 and sub.n_details_unknown.gt(0).sum() == 10
    assert sub.loc[sub.district.eq("Thane"), "n_details_unknown"].item() == 15
    assert sub[DEPTH + ["n_details_unknown"]].sum(axis=1).eq(sub.total).all()
    # The published in-use share omits unknown status. Expose its denominator.
    data["known_status"] = data.total - data.n_details_unknown
    data["in_use_pct_known"] = (100 * data.in_use / data.known_status.where(data.known_status > 0)).round(4)
    assert data.loc[data.total.eq(0), "in_use_pct_known"].isna().all()
    data["mapped"] = data.status.isin(["counts", "no_wells_in_state"])
    assert data.loc[data.mapped, "total"].notna().all()
    assert data.loc[data.status.eq("counts_pre_split"), "total"].sum() == 2448130
    assert not data.loc[data.district.isin(["Tirunelveli", "Tenkasi"]), "mapped"].any()
    print(data.groupby("status").total.agg(["size", "sum"]))
    # Join to the checked copy of the same reference geometry by both LGD keys.
    areas = districts(source)
    keys = ["state_lgd", "dist_lgd"]
    selected = data.loc[data.mapped].copy()
    order = areas.set_index(keys).loc[pd.MultiIndex.from_frame(selected[keys])]
    assert order.dtname.tolist() == selected.district.tolist()
    good = selected.geometry.is_valid.to_numpy()
    assert sh.equals(sh.normalize(order.geometry.to_numpy()[good]),
                     sh.normalize(selected.geometry.to_numpy()[good])).all()
    table = data.drop(columns="geometry")
    mapped = areas[keys + ["geometry", "repaired"]].merge(table.loc[table.mapped], on=keys, validate="1:1")
    assert len(mapped) == 592 and mapped.total.eq(0).sum() == 22
    csv(out, "irrigation-wells", table)
    export(out, "irrigation-wells", mapped)


if __name__ == "__main__":
    build(*inputs("water/irrigation-wells"))
