"""Locate RBI digital banking units and recover calendar dates in Indian time."""
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points
from site_states import check_state


FIELDS = {"part1Code": "unit_code", "bank": "bank", "branch": "branch", "center": "centre",
          "district": "source_district", "state": "source_state", "bankGroup": "bank_group",
          "populationGroup": "population_group", "actualOpenDate": "timestamp_ms",
          "statusType": "status", "type": "unit_type"}
COUNTS = {
    "digital-banking": {"mapped": 111},
}


def build(source, out):
    frame = read_points(source, "digital-banking", FIELDS)
    assert frame.unit_code.is_unique and frame.unit_code.notna().all()
    assert frame.geometry.is_unique and frame.bank.nunique() == 27
    assert frame.pop("unit_type").eq("DBU").all() and frame.pop("status").eq("OPENED").all()
    dates = pd.to_datetime(frame.pop("timestamp_ms"), unit="ms", utc=True)
    frame["opened"] = dates.dt.tz_convert("Asia/Kolkata").dt.strftime("%Y-%m-%d")
    assert frame.loc[frame.unit_code == "024043J", "opened"].item() == "2022-07-01"
    assert frame.opened.eq("2022-10-16").sum() == 39
    located = place(frame, boundaries(source))
    check_state(located)
    finish(out, "digital-banking", located, COUNTS["digital-banking"])


if __name__ == "__main__":
    build(*inputs("economy/digital-banking"))
