"""Check MeitY Common Service Centre and Gram Manchitra Aadhaar locations."""
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {
    "common-service": {"cscid": "centre_id", "st_name": "source_state", "dt_name": "source_district",
                       "csc_stlgd": "source_state_lgd", "csc_dtlgd": "source_dist_lgd"},
    "aadhaar": {"objectid": "record_id", "device_typ": "device", "pincode": "pin",
                "state": "source_state", "district": "source_district"},
}
COUNTS = {
    "common-service": {"mapped": 389222, "district_code_mismatch": 11195, "state_mismatch": 326,
                      "district_unclear": 313, "shared_point": 110, "outside_outline": 88, "state_code_mismatch": 12, "repeat": 2},
    "aadhaar": {"mapped": 78095, "shared_point": 643, "state_mismatch": 160, "district_unclear": 85,
               "outside_outline": 40},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, {**fields, "lat": "y", "long": "x"})
        assert (frame.pop("x").astype(float) - frame.geometry.x).abs().le(1e-5).all()
        assert (frame.pop("y").astype(float) - frame.geometry.y).abs().le(1e-5).all()
        repeat = pd.Series(False, index=frame.index)
        if stem == "common-service":
            assert frame.centre_id.str.fullmatch(r"\d{12}").all()
            repeat = frame.drop(columns="source_row").duplicated()
            assert repeat.sum() == 2 and frame.loc[~repeat, "centre_id"].is_unique
        else:
            assert frame.record_id.is_unique and set(frame.device) == {"ECMP", "CELC", "UCL"}
            assert frame.pin.between(100000, 999999).all() and frame.pin.mod(1).eq(0).all()
            frame["pin"] = frame.pin.astype(int).astype(str)

        sites = place(frame, limits)
        withhold(sites, repeat, "repeat")
        check_state(sites)
        if stem == "common-service":
            withhold(sites, sites.source_state_lgd.ne(sites.state_lgd), "state_code_mismatch")
            withhold(sites, sites.source_dist_lgd.ne(sites.dist_lgd), "district_code_mismatch")
        distinct = frame.loc[~repeat, "geometry"]
        shared = distinct.index[distinct.duplicated(keep=False)]
        withhold(sites, sites.index.isin(shared), "shared_point")
        finish(out, stem, sites, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("infrastructure/service-centres"))
