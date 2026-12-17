"""Separate industrial footprints from reported point locations."""
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, polygons, read_layer


def normal(labels):
    return labels.str.upper().str.replace("&", "AND").str.replace("[^A-Z0-9]", "", regex=True)


def build(source, out):
    fields = ["objectid", "park_name", "park_type", "sector", "st_name", "st_lgc", "dist_name",
              "dist_lgc", "dist_cencd", "sub_dist", "vname", "land_cat", "public_pri"]
    data = read_layer(source / "raw-industrial-parks.parquet", fields)
    assert len(data) == 4248 and data.objectid.is_unique
    log = data[["objectid", "st_lgc", "dist_lgc"]].copy()
    log["status"] = data.geom_type
    log["retained_id"] = pd.Series(index=log.index, dtype="string")
    log["geometry_repair"] = ~data.is_valid
    area = data.geom_type.isin(["Polygon", "MultiPolygon"])
    assert area.sum() == 2837 and data.geom_type.eq("Point").sum() == 1410
    log.loc[~area & data.geom_type.ne("Point"), "status"] = "line_excluded"
    log.loc[area, "status"] = "failed_area_check"
    footprints = polygons(data.loc[area])
    points = data.loc[data.geom_type == "Point"].copy()
    points["repaired"] = False
    border = country()
    lgd = districts(source)
    states = dict(zip(lgd.stname, lgd.state_lgd))
    lookup = dict(zip(normal(pd.Series(list(states))), states.values()))
    lookup.update(DADRAANDNAGARHAVELI=38, DAMANANDDIU=38, LADAKHUT=37)
    for name, group in [("park-footprints", footprints), ("park-points", points)]:
        inside = sh.covers(border, group.geometry.to_numpy())
        point = group.representative_point()
        ids = locate(point.to_numpy(), lgd)
        group["state_lgd"] = ids // 10000
        group["dist_lgd"] = ids % 10000
        group["lgd_name"] = group.dist_lgd.map(dict(zip(lgd.dist_lgd, lgd.dtname)))
        group["district_name_differs"] = normal(group.lgd_name).ne(normal(group.dist_name))
        group["code_differs"] = group.dist_lgd.ne(pd.to_numeric(group.dist_lgc, errors="coerce"))
        # The source field mixes Census and LGD codes. Use the district of an
        # interior point for indexing, never as evidence that a park fits inside it.
        agrees = normal(group.st_name).map(lookup).eq(group.state_lgd)
        log.loc[group.index, "status"] = "state_mismatch"
        log.loc[group.index[ids == 0], "status"] = "district_uncertain"
        log.loc[group.index[~inside], "status"] = "outside_outline"
        group = group.loc[inside & agrees & (ids > 0)].copy()
        log.loc[group.index, "status"] = "missing_name"
        group = group.loc[group.park_name.fillna("").str.strip().ne("")].copy()
        group["park_name"] = group.park_name.str.strip()
        log.loc[group.index, ["state_lgd", "dist_lgd"]] = group[["state_lgd", "dist_lgd"]]
        # Count each distinct mapped feature once. Different source IDs can
        # describe exactly the same shape and attributes. Keep a full crosswalk.
        group["shape"] = sh.to_wkb(sh.normalize(group.geometry.to_numpy()))
        group = group.sort_values("objectid")
        compare = [key for key in fields if key != "objectid"] + ["shape"]
        group["first_id"] = group.groupby(compare, dropna=False, sort=False).objectid.transform("first")
        log.loc[group.index, "retained_id"] = group.first_id
        log.loc[group.index, "status"] = "same_feature"
        group = group.loc[group.objectid.eq(group.first_id)].copy()
        group["shared_shape"] = group.duplicated("shape", keep=False)
        log.loc[group.index, "status"] = name
        export(out, name, group.drop(columns=["shape", "first_id"]))
    for col in ["state_lgd", "dist_lgd"]:
        log[col] = log[col].astype("Int64")
    assert log.status.eq("line_excluded").sum() == 1
    assert not log.status.isin(["Point", "MultiPolygon", "Polygon"]).any()
    print(log.status.value_counts().to_dict())
    csv(out, "park-index", log)


if __name__ == "__main__":
    build(*inputs("economy/industrial-parks"))
