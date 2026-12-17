"""Link FY 2025-26 reporting periods to LGD districts."""
import pandas as pd

from layers import csv, districts, export, inputs


def build(source, out):
    names = {
        "Total_Households_Worked": "households",
        "Total_No_of_HHs_completed_100_Days_of_Wage_Employment": "households_100_days",
        "Total_Individuals_Worked": "workers",
        "Average_days_of_employment_provided_per_Household": "mean_days",
        "Average_Wage_rate_per_day_per_person": "mean_daily_wage",
        "Women_Persondays": "women_person_days",
        "SC_persondays": "sc_person_days",
        "ST_persondays": "st_person_days",
        "Total_Exp": "expenditure_lakh",
    }
    keys = ["state_lgd", "dist_lgd"]
    columns = keys + ["state_code", "district_code", "district_name", "fin_year", "month", *names]
    data = pd.read_parquet(source / "raw-mgnrega-2025-26.parquet", columns=columns).rename(columns=names)
    assert data.month.isna().sum() == 46
    t = data.dropna(subset=["month"]).copy()
    assert t.fin_year.eq("2025-2026").all() and len(t) == 739
    assert not t.duplicated(["state_code", "district_code"]).any()
    months = {"April": "2025-04", "May": "2025-05", "Sep": "2025-09", "Dec": "2025-12",
              "Jan": "2026-01", "Feb": "2026-02", "March": "2026-03"}
    t["report_month"] = t.pop("month").map(months)
    assert t.report_month.notna().all() and t.report_month.eq("2026-03").sum() == 719
    for col in ["households", "households_100_days", "workers", "women_person_days",
                "sc_person_days", "st_person_days"]:
        t[col] = t[col].astype("Int64")
    assert t.households_100_days.between(0, t.households).all()
    assert (t.workers >= t.households).all()
    t["pct_100_days"] = (100 * t.households_100_days / t.households.where(t.households > 0)).round(6)
    assert t.loc[t.report_month.eq("2026-03"), "pct_100_days"].count() == 714
    base = districts(source).drop(columns="key")
    layer = base.merge(t, on=keys, validate="1:1").sort_values(keys)
    assert len(layer) == len(t)
    csv(out, "mgnrega-2025-26", layer.drop(columns="geometry"))
    export(out, "mgnrega-2025-26", layer)


if __name__ == "__main__":
    build(*inputs("economy/mgnrega"))
