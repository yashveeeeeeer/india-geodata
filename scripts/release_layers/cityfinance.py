"""Make a two-year municipal income and expenditure panel."""
import pandas as pd
import shapely as geom

from layers import country, csv, districts, export, inputs, locate, polygons, read_layer

STATES = {
    "MP": 23, "BR": 10, "JH": 20, "AP": 28, "MH": 27, "OD": 21, "GJ": 24, "AS": 18,
    "RJ": 8, "UK": 5, "PB": 3, "TN": 33, "TS": 36, "KL": 32, "UP": 9, "CG": 22,
    "KA": 29, "HP": 2, "SK": 11, "HR": 6,
}


def build(source, out):
    fields = ["cf_ulb_id", "cf_ulb_name", "cf_ulb_type", "cf_state", "ulbcode", "ulbnm", "join_key"]
    years = ["2021_22", "2022_23"]
    columns = [f"total_{measure}_{year}" for year in years for measure in ("income", "expenditure")]
    table = read_layer(source / "raw-cityfinance.parquet", fields + columns)
    assert len(table) == 3368
    t = table.loc[table.cf_ulb_id.notna() & ~table.cf_ulb_id.duplicated(keep=False)].copy()
    rows = []
    for year in years:
        income, spend = f"total_income_{year}", f"total_expenditure_{year}"
        keep = t[income].gt(0) & t[spend].ge(0)
        annual = t.loc[keep, ["cf_ulb_id", income, spend]].rename(
            columns={income: "income_inr", spend: "expenditure_inr"})
        annual["year"] = year.replace("_", "-")
        rows.append(annual)
        # Incomplete pairs stay missing in the wide file as well.
        t.loc[~keep, [income, spend]] = None
    panel = pd.concat(rows, ignore_index=True)
    assert not panel.duplicated(["cf_ulb_id", "year"]).any()
    layer = polygons(t[t.cf_ulb_id.isin(panel.cf_ulb_id)])
    areas = districts(source)
    points = layer.geometry.representative_point().to_numpy()
    layer["key"] = locate(points, areas)
    valid = geom.contains(country(), points) & layer.cf_state.map(STATES).eq(layer.key // 10000)
    print("Ambiguous or inconsistent", layer.loc[~valid, "cf_ulb_name"].tolist())
    layer = layer.loc[valid].merge(areas.drop(columns=["geometry", "repaired"]), on="key", validate="m:1")
    layer = layer.drop(columns="key").sort_values("cf_ulb_id")
    ids = ["cf_ulb_id", "cf_ulb_name", "state_lgd", "dist_lgd"]
    panel = panel.merge(layer[ids], on="cf_ulb_id", validate="m:1").sort_values(["cf_ulb_id", "year"])
    assert panel.groupby("year").size().to_list() == [2597, 1678]
    assert panel.groupby("cf_ulb_id").size().eq(2).sum() == 1539
    assert len(layer) == 2736 and layer.cf_ulb_id.is_unique
    csv(out, "municipal-accounts", panel)
    export(out, "municipalities", layer)


if __name__ == "__main__":
    build(*inputs("urban/municipal-finance"))
