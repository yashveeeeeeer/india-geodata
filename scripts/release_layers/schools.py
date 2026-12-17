"""Deduplicate the NCOG school export and check declared LGD districts."""
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
import shapely as geom

from layers import country, csv, districts, export, inputs, locate


def unique_records(path):
    data = pq.read_table(path)
    assert len(data) == 2940912
    order = pc.sort_indices(data.column("gid")).to_numpy()
    fields = ["gid", "udise_sch_", "school_nam", "lgd_state_", "lgd_distri",
              "sch_mgmt", "sch_cate_1", "tot_enr__2", "total_teac", "geometry"]
    batches = []
    for start in range(0, len(data), 65536):
        batch = data.take(order[start:start + 65536]).drop(["id"])
        first, second = [batch.take(np.arange(i, len(batch), 2)) for i in (0, 1)]
        if not first.equals(second):
            raise ValueError("Conflicting school records within a source pair")
        batches.append(first.select(fields).to_pandas())
    rows = pd.concat(batches, ignore_index=True)
    assert len(rows) == 1470456 and rows.gid.is_unique
    return rows


def build(source, out):
    areas = districts(source)
    rows = unique_records(source / "raw-udise.parquet")
    assert rows.udise_sch_.isna().sum() == 460826
    t = rows.loc[rows.udise_sch_.str.fullmatch("[0-9]{11}", na=False)].copy()
    assert len(t) == 1009501 and t.udise_sch_.is_unique
    points = geom.from_wkb(t.pop("geometry").to_numpy())
    t["key"] = t.lgd_state_ * 10000 + t.lgd_distri
    mask = geom.contains(country(), points) & (locate(points, areas) == t.key.to_numpy())
    t = gpd.GeoDataFrame(t.loc[mask], geometry=points[mask], crs=4326)
    t = t.rename(columns={"udise_sch_": "school_code", "school_nam": "school_name",
                          "sch_mgmt": "management", "sch_cate_1": "category",
                          "tot_enr__2": "enrolment", "total_teac": "teachers"})
    t = t.drop(columns=["lgd_state_", "lgd_distri"])
    t = t.merge(areas.drop(columns=["geometry", "repaired"]), on="key", validate="m:1")
    assert len(t) == 943888
    for col in ["school_name", "management", "category"]:
        t[col] = t[col].str.strip().replace("", None)
    for col in ["enrolment", "teachers"]:
        t[col] = t[col].astype("Int64")
        assert t[col].dropna().ge(0).all()
    t["in_ratio"] = (t.enrolment.gt(0) & t.teachers.gt(0)).fillna(False)
    assert t.in_ratio.sum() == 931449
    t["shared_point"] = t.geometry.duplicated(keep=False)
    counts = t.groupby("key").size().rename("mapped_schools")
    matched = t.loc[t.in_ratio].groupby("key").agg(
        ratio_schools=("school_code", "size"), pupils=("enrolment", "sum"), teachers=("teachers", "sum"))
    summary = areas.drop(columns=["geometry", "repaired"]).join(counts, on="key").join(matched, on="key")
    for name in ["mapped_schools", "ratio_schools"]:
        summary[name] = summary[name].fillna(0).astype("int64")
    ratio = summary.pupils / summary.teachers
    summary["pupils_per_teacher"] = ratio.where(summary.ratio_schools >= 25).round(6)
    assert summary.pupils_per_teacher.count() == 602
    csv(out, "school-districts", summary.sort_values("key").drop(columns="key"))
    export(out, "schools", t.drop(columns="key").sort_values("school_code"))


if __name__ == "__main__":
    build(*inputs("education/school-profiles"))
