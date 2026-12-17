"""India-WRIS station summaries and a separate Atal Bhujal seasonal panel."""
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, read_layer


def assign(frame, areas, border):
    points = frame.geometry.to_numpy()
    assert frame.geom_type.eq("Point").all() and frame.is_valid.all()
    keys = locate(points, areas)
    frame["state_lgd"] = keys // 10000
    frame["dist_lgd"] = keys % 10000
    frame["shared_location"] = frame.geometry.duplicated(False)
    return (keys > 0) & sh.contains(border, points)


def stations(source, out, areas, border):
    readings = ["last_depth_m", "premonsoon_depth_m", "postmonsoon_depth_m"]
    cols = ["station_code", "station_name", "agency_name", "state_name", "district_name",
            "first_reading", "last_reading", "n_readings", "premonsoon_year",
            "postmonsoon_year", "series_complete", "lat", "long", *readings]
    frame = read_layer(source / "raw-wris.parquet", cols)
    assert len(frame) == 92973 and frame.station_code.is_unique and frame.station_code.notna().all()
    assert np.allclose(frame.geometry.x, frame.long) and np.allclose(frame.geometry.y, frame.lat)
    states = dict(zip(areas.stname, areas.state_lgd))
    states["DADRA & NAGAR HAVELI"] = 38
    inside = assign(frame, areas, border)
    check = frame.state_name.str.upper().map(states).eq(frame.state_lgd)
    log = frame[["station_code"]].copy()
    log["status"] = np.select([~frame.n_readings.gt(0), ~inside, ~check],
                              ["no_readings", "location_unresolved", "state_mismatch"], "mapped")
    assert log.status.eq("no_readings").sum() == 25867
    for field in readings:
        depth = frame[field]
        # This screen is conservative. A negative value may be an artesian
        # head. Neither change its sign nor assume a different unit.
        flag = np.select([depth.abs().eq(999), depth.lt(0), depth.gt(300)],
                         ["sentinel", "negative", "over_300_m"], "")
        log[field + "_flag"] = flag
        frame.loc[flag != "", field] = np.nan
    print(log.status.value_counts().to_dict())
    frame = frame.loc[log.status.eq("mapped")].copy()
    for season in ["premonsoon", "postmonsoon"]:
        yr = season + "_year"
        frame[yr] = frame[yr].astype("Int64")
        assert (frame[yr].dropna().between(1931, 2024)).all()
    assert frame.first_reading.le(frame.last_reading).all()
    usable = frame[readings].notna().any(axis=1)
    frame["paired"] = (frame.premonsoon_year.eq(frame.postmonsoon_year).fillna(False)
                       & frame[readings[1:]].notna().all(axis=1)).astype(bool)
    print("Pairs", frame.paired.sum(), "no usable depths", (~usable).sum())
    log.loc[frame.index[~usable], "status"] = "no_usable_depth"
    csv(out, "wris-checks", log)
    export(out, "wris-stations", frame.loc[usable].drop(columns=["lat", "long"]))


def wells(source, out, areas, border):
    path = source / "raw-atal-bhujal.parquet"
    raw = pq.read_table(path).to_pandas()
    assert len(raw) == 5490 and raw["Sr No"].is_unique
    fields = [x for x in raw.columns if "-monsoon_" in x]
    frame = read_layer(path, ["Sr No", "Well_ID", "Site_Name", "TYPE", "SOURCE", "Village",
                              "State_Name_With_LGD_Code", "District_Name_With_LGD_Code",
                              "Aquifer", "Well_Depth (meters)"])
    frame = frame.rename(columns={"Sr No": "source_row", "Well_ID": "well_id", "Site_Name": "site",
                                  "TYPE": "well_type", "SOURCE": "agency", "Village": "village",
                                  "Aquifer": "aquifer", "Well_Depth (meters)": "well_depth_m",
                                  "State_Name_With_LGD_Code": "source_state",
                                  "District_Name_With_LGD_Code": "source_district"})
    assert frame.source_row.equals(raw["Sr No"])
    inside = assign(frame, areas, border)
    state = frame.source_state.str.split("_").str[-1].astype(int)
    district = frame.source_district.str.split("_").str[-1].astype(int)
    frame["well_id"] = frame.well_id.replace("NA", None)
    frame["id_reused"] = frame.well_id.notna() & frame.well_id.duplicated(False)
    # Compare every attribute and every annual value, including the geometry.
    duplicate = raw.drop(columns="Sr No").duplicated()
    assert frame.loc[duplicate, "source_row"].tolist() == [4659]
    same = frame.loc[~duplicate & frame.well_id.notna()]
    conflict = same.index[same.duplicated(["well_id", "geometry"], False)]
    assert set(frame.loc[conflict, "source_row"]) == {130, 131, 132, 133}
    status = np.select([duplicate, frame.index.isin(conflict), ~inside,
                        state.ne(frame.state_lgd), district.ne(frame.dist_lgd)],
                       ["duplicate_of_4658", "conflicting_series", "location_unresolved",
                        "state_mismatch", "district_mismatch"], "mapped")
    checks = pd.DataFrame({"source_row": frame.source_row, "status": status})
    checks["depth_missing"] = frame.well_depth_m.le(0)
    frame.loc[checks.depth_missing, "well_depth_m"] = np.nan
    print(checks.status.value_counts().to_dict())
    csv(out, "atal-checks", checks)
    frame = frame.loc[status == "mapped"].copy()
    table = raw.loc[frame.index, ["Sr No", *fields]].rename(columns={"Sr No": "source_row"})
    panel = table.melt(id_vars="source_row", var_name="period", value_name="reading")
    panel[["season", "year"]] = panel.period.str.extract(r"^(Pre|Post)-monsoon_(\d{4})")
    panel["year"] = panel.year.astype(int)
    panel["season"] = panel.season.str.lower()
    panel["depth_m"] = pd.to_numeric(panel.reading, errors="coerce")
    panel["status"] = panel.reading.astype("string").str.strip().str.lower().fillna("missing")
    panel.loc[panel.depth_m.notna(), "status"] = "measured"
    panel.loc[panel.depth_m.lt(0), "status"] = "negative"
    limit = panel.source_row.map(frame.set_index("source_row").well_depth_m)
    panel.loc[panel.depth_m.gt(limit), "status"] = "exceeds_well_depth"
    panel.loc[panel.status.ne("measured"), "depth_m"] = np.nan
    keys = ["source_row", "year", "season"]
    assert len(panel) == 16 * len(frame) and not panel.duplicated(keys).any()
    assert set(panel.year) == set(range(2015, 2023))
    assert panel.loc[panel.status.eq("dry"), "depth_m"].isna().all()
    frame["readings"] = frame.source_row.map(panel.groupby("source_row").depth_m.count())
    print(panel.status.value_counts().to_dict())
    csv(out, "atal-levels", panel[[*keys, "depth_m", "status"]].sort_values(keys))
    export(out, "atal-wells", frame)


if __name__ == "__main__":
    source, out = inputs("water/groundwater-levels")
    areas, border = districts(source), country()
    stations(source, out, areas, border)
    wells(source, out, areas, border)
