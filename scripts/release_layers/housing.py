"""Build separate district and city releases from the two PMAY-U reports."""
import re

import pandas as pd

from district_tables import link, normal, state_name, tables
from layers import country, csv, districts, export, inputs, locate, polygons, read_layer


def number(value, kind=int):
    return None if value == "-" else kind(re.sub(r"[\s,]", "", value))


def reports(source, out):
    records = []
    for row in tables(source / "raw-pmay-districts.pdf"):
        if row[0].isdigit():
            records.append([int(row[0]), row[1], row[2], *map(number, row[3:])])
    counts = ["sanctioned", "grounded", "completed", "occupied"]
    data = pd.DataFrame(records, columns=["serial", "state", "district", *counts])
    data[counts] = data[counts].astype("Int64")
    assert len(data) == 752 and not data.duplicated(["state", "serial"]).any()
    assert data.sanctioned.sum() == 12768032 and data.occupied.isna().sum() == 2
    # JnNURM homes enter some stages. Keep each reported count on its own.
    data["stage_order_flag"] = data[counts].diff(axis=1).gt(0).any(axis=1)
    assert data.loc[data.district.eq("Medchal Malkajgiri"), "stage_order_flag"].all()
    areas = link(source, data)
    clean = areas.merge(data.dropna(subset=["dist_lgd"]), on=["state_lgd", "dist_lgd"],
                        validate="1:1")
    csv(out, "pmay-districts", data)
    export(out, "pmay-districts", clean)

    records = []
    state = None
    for row in tables(source / "raw-pmay-cities.pdf"):
        if not row[0] and row[1] and not any(row[2:]):
            state = row[1]
        if row[0].isdigit():
            records.append([int(row[0]), state, row[1], *[number(x, float) for x in row[2:5]],
                            *map(number, row[5:])])
    data = pd.DataFrame(records, columns=["serial", "state", "urban_area", "investment_crore",
                                         "central_sanctioned_crore", "central_released_crore", *counts[:3]])
    data[counts[:3]] = data[counts[:3]].astype("Int64")
    assert len(data) == 5113 and data.state.nunique() == 35
    assert not data.duplicated(["state", "serial"]).any() and data.completed.isna().sum() == 229
    cities(source, out, data)


def cities(source, out, data):
    areas = districts(source)
    states = dict(zip(areas.stname.map(normal), areas.state_lgd))
    codes = dict(zip("JK HP PB CH UK HR DL RJ UP BR SK AR NL MN MZ TR ML AS WB JH OD CG MP GJ MH AP KA GA LD KL TN PY AN TS LA DH".split(),
                     [*range(1, 25), *range(27, 39)], strict=True))
    fields = ["cf_ulb_id", "cf_ulb_name", "cf_ulb_type", "cf_state"]
    units = read_layer(source / "raw-cityfinance.parquet", fields)
    units = units.loc[units.cf_ulb_id.notna() & ~units.cf_ulb_id.duplicated(False)].copy()
    units["state_lgd"] = units.cf_state.map(codes)
    suffix = (r" (CITY MUNICIPAL COUNCIL|TOWN MUNICIPAL COUNCIL|MUNICIPAL CORPORATION|"
              r"MUNICIPAL COUNCIL|MUNICIPAL BOARD|MUNICIPALITY|NAGAR PANCHAYAT|"
              r"TOWN PANCHAYAT|NAGAR PALIKA PARISHAD|NAGAR PARISHAD)$")
    units["place"] = units.cf_ulb_name.str.upper().str.strip().str.replace(suffix, "", regex=True).map(normal)
    units["kind"] = units.cf_ulb_type.map(normal)
    keys = ["state_lgd", "place", "kind"]
    units = polygons(units.loc[~units.duplicated(keys, False)])
    points = units.representative_point()
    mapped = locate(points.to_numpy(), areas)
    units = units.loc[(mapped // 10000 == units.state_lgd) & points.within(country())]
    data["state_lgd"] = data.state.map(state_name).map(states)
    names = data.urban_area.str.rsplit(",", n=1, expand=True)
    data["place"] = names[0].map(normal)
    data["kind"] = names[1].fillna("").map(normal)
    data["match"] = "unresolved"
    candidates = data.loc[~data.duplicated(keys, False) & data.kind.ne("")]
    matched = units.merge(candidates, on=keys, validate="1:1")
    assert "cf_ulb_id" in matched and matched.cf_ulb_id.is_unique
    data = data.merge(matched[["state", "serial", "cf_ulb_id"]], how="left",
                      on=["state", "serial"], validate="1:1")
    data.loc[data.cf_ulb_id.notna(), "match"] = "state_name_type"
    matched["match"] = "state_name_type"
    csv(out, "pmay-cities", data.drop(columns=["place", "kind"]))
    export(out, "pmay-cities", matched.drop(columns=["place", "kind"]))


if __name__ == "__main__":
    reports(*inputs("urban/urban-housing"))
