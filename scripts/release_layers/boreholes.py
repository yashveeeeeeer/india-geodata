"""Verify NGDR drilling dates, reported lengths and point locations."""
import numpy as np
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points


def build(source, out):
    fields = {"id": "record_id", "borehole_id": "borehole_id", "borehole_name": "name",
              "commodity_name": "commodity", "length_m": "length_m",
              "date_starting": "start_date", "date_closing": "end_date",
              "longitude_dd": "lon", "latitude_dd": "lat"}
    f = read_points(source, "boreholes", fields)
    assert len(f) == 6904 and f.record_id.is_unique and f.borehole_id.dropna().is_unique
    assert np.array_equal(f.geometry.x, f.pop("lon")) and np.array_equal(f.geometry.y, f.pop("lat"))
    f["borehole_id"] = f.borehole_id.astype("Int64").astype("string")
    assert f.length_m.dropna().gt(0).all()
    start, end = [pd.to_datetime(f[c], format="%d/%m/%Y", errors="coerce")
                  for c in ("start_date", "end_date")]
    # The source contains damaged date strings and closing years in the 2100s.
    start = start.where(start.between("1900-01-01", "2027-01-02"))
    end = end.where(end.between("1900-01-01", "2027-01-02"))
    reversed_dates = start > end
    start = start.mask(reversed_dates)
    end = end.mask(reversed_dates)
    f["date_withheld"] = ((f.start_date.notna() & start.isna()) |
                          (f.end_date.notna() & end.isna()))
    f["start_date"] = start.dt.strftime("%Y-%m-%d")
    f["end_date"] = end.dt.strftime("%Y-%m-%d")
    f["shared_point"] = f.geometry.duplicated(keep=False)
    result = place(f, boundaries(source))
    finish(out, "boreholes", result, {'mapped': 6898, 'outside_outline': 5, 'district_unclear': 1})


if __name__ == "__main__":
    build(*inputs("environment/boreholes"))
