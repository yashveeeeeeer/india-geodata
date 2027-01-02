"""Retain named Anganwadi records with unambiguous locations."""
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold


def build(source, out):
    fields = {"id": "feature_id", "awc_name": "centre", "awc_code": "source_code",
              "stcode_lg": "reported_state", "latitude": "lat", "longitude": "lon"}
    f = read_points(source, "anganwadis", fields)
    assert len(f) == 1224038
    # Source codes include decimal strings. Their original padding is unknown.
    f["source_code"] = f.source_code.mask(f.source_code.eq("0E-11"))
    f["centre"] = f.centre.mask(f.centre.str.casefold().isin(
        ["null", "unknown", "na", "n/a", "0", "nil", "-", "none", "not available"]))
    f["shared_point"] = f.geometry.duplicated(keep=False)
    for axis, col in [(f.geometry.x, "lon"), (f.geometry.y, "lat")]:
        value = pd.to_numeric(f.pop(col), errors="raise")
        assert (value.isna() | (axis - value).abs().lt(1e-6)).all()
    f["reported_state"] = pd.to_numeric(f.reported_state).astype("Int64").replace(0, pd.NA)
    result = place(f, boundaries(source))
    withhold(result, result.centre.isna(), "no_centre_name")
    withhold(result, result.source_code.isna(), "no_centre_code")
    withhold(result, result.source_code.duplicated(keep=False), "repeated_code")
    withhold(result, result.reported_state.ne(result.state_lgd).fillna(False), "state_mismatch")
    finish(out, "anganwadis", result, {"mapped": 755880, "no_centre_name": 462464,
                                        "no_centre_code": 3297, "outside_outline": 1106,
                                        "district_unclear": 953, "state_mismatch": 332,
                                        "boundary_mismatch": 2, "state_unclear": 2,
                                        "repeated_code": 2})


if __name__ == "__main__":
    build(*inputs("healthcare/anganwadis"))
