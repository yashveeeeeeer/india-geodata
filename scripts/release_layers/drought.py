"""One record per watershed and monsoon in the CoRE Stack extract."""
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, read_layer


YEARS = range(2017, 2025)
CLASSES = {"w_no": "none", "w_mld": "mild", "w_mod": "moderate", "w_sev": "severe"}


def monsoon(frame, year):
    suffix = "_" + str(year)
    series = frame["drlb" + suffix]
    present = series.notna()
    assert series[present].str.fullmatch(r"\[[0-3](,[0-3])*\]").all()
    counts = pd.DataFrame(index=frame.index)
    for number, (prefix, severity) in enumerate(CLASSES.items()):
        counts[severity] = series.str.count(str(number)).astype("Int64")
        assert counts[severity].eq(frame[prefix + suffix]).fillna(~present).all()
    total = counts.sum(axis=1, min_count=4)
    given = frame["t_wks" + suffix]
    assert not (given.notna() & total.ne(given).fillna(True)).any()
    # Neighbouring administrative extracts can have different weekly labels
    # for the same shape. A missing season contributes no vote.
    data = pd.DataFrame({"uid": frame.uid, "weeks": total, "weekly_codes": series,
                         "filled_total": present & given.isna()})
    reported = data.loc[present].copy()
    conflict = reported.groupby("uid").weekly_codes.nunique().gt(1)
    reported["filled_total"] = reported.groupby("uid").filled_total.transform("any")
    one = reported.drop_duplicates("uid").join(counts).set_index("uid")
    one = one.reindex(frame.uid.unique())
    one["status"] = "reported"
    one.loc[one.filled_total.eq(True), "status"] = "recounted"
    one.loc[one.weeks.isna(), "status"] = "missing"
    bad = conflict.index[conflict]
    one.loc[bad, ["weeks", "weekly_codes", *CLASSES.values()]] = pd.NA
    one.loc[bad, "status"] = "conflict"
    one["year"] = year
    return one.drop(columns="filled_total").reset_index()


def build(source, out):
    labels = ["uid", "stac_state", "stac_district", "stac_tehsil"]
    fields = [f"{name}_{year}" for year in YEARS for name in [*CLASSES, "drlb", "t_wks"]]
    frame = read_layer(source / "raw-drought.parquet", labels + fields)
    assert len(frame) == 58368 and frame.uid.nunique() == 49613
    assert frame.uid.str.fullmatch("[0-9]+_[0-9]+").all()
    assert not frame.duplicated(labels).any()
    # Normalising ring order and direction preserves all coordinates.
    shape = pd.Series(sh.to_wkb(sh.normalize(frame.geometry.to_numpy())))
    variants = shape.groupby(frame.uid).nunique()
    assert variants.gt(1).sum() == 1644
    log = frame[labels].copy()
    log["status"] = "shape_conflict"
    unique = frame.loc[frame.uid.map(variants).eq(1)].drop_duplicates("uid")
    assert not shape.loc[unique.index].duplicated().any()
    del shape
    mapped = unique[["uid", "geometry"]].copy()
    geo = mapped.geometry.to_numpy()
    assert sh.is_valid(geo).all() and not sh.is_empty(geo).any()
    # Do not retain competing footprints that each cover another interior point.
    pts = sh.point_on_surface(geo)
    i, j = sh.STRtree(geo).query(pts, predicate="within")
    overlap = np.unique(np.concatenate([i[i != j], j[i != j]]))
    # Screen beyond narrow boundary slivers in metres. Measure each candidate
    # on the full projected shapes and withhold both if more than one percent
    # of the smaller watershed overlaps. Do not clip the source geometries.
    metric = mapped.to_crs(6933).geometry.to_numpy()
    core = sh.buffer(sh.simplify(metric, 2), -12, quad_segs=1)
    a, b = sh.STRtree(metric).query(core, predicate="intersects")
    pairs = np.unique(np.sort(np.column_stack([a[a != b], b[a != b]])), axis=0)
    left, right = metric[pairs[:, 0]], metric[pairs[:, 1]]
    common = sh.area(sh.intersection(left, right))
    substantial = common > 0.01 * np.minimum(sh.area(left), sh.area(right))
    assert substantial.sum() == 8
    overlap = np.union1d(overlap, pairs[substantial].ravel())
    del core, metric
    key = locate(pts, districts(source))
    reason = np.select([np.isin(np.arange(len(geo)), overlap), key == 0, ~sh.covers(country(), geo)],
                       ["overlap", "district_unresolved", "outside_outline"], "accepted")
    mapped["state_lgd"] = key // 10000
    mapped["dist_lgd"] = key % 10000
    log["status"] = log.uid.map(dict(zip(mapped.uid, reason))).fillna("shape_conflict")
    valid = frame.loc[log.status.eq("accepted")]
    panel = pd.concat([monsoon(valid, year) for year in YEARS], ignore_index=True)
    usable = panel.groupby("uid").weeks.count()
    log.loc[log.uid.isin(usable.index[usable == 0]), "status"] = "no_usable_year"
    mapped = mapped.loc[mapped.uid.isin(usable.index[usable > 0])].copy()
    panel = panel.loc[panel.uid.isin(mapped.uid)].copy()
    mapped["years_reported"] = mapped.uid.map(usable)
    mapped["source_rows"] = mapped.uid.map(frame.uid.value_counts())
    mapped["area_ha"] = (mapped.to_crs(6933).area / 10000).round(3)
    assert len(panel) == len(mapped) * 8 and not panel.duplicated(["uid", "year"]).any()
    assert panel.loc[panel.status.isin(["missing", "conflict"]), "weeks"].isna().all()
    assert panel.weeks.dropna().between(18, 25).all()
    print(log.status.value_counts().to_dict(), panel.status.value_counts().to_dict())
    print(panel.groupby("year").weeks.count().to_dict())
    csv(out, "watershed-index", log)
    csv(out, "drought-weeks", panel.sort_values(["uid", "year"]))
    export(out, "watersheds", mapped)


if __name__ == "__main__":
    build(*inputs("environment/watershed-drought"))
