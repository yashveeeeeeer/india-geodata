"""Map named REC project records with corroborated substation positions."""
import numpy as np
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state, state_name


FIELDS = {
    "plan": "scheme", "objectid": "record_id", "ss_name": "substation",
    "state": "source_state", "district": "source_district", "state_rec": "rec_state",
    "ss_type": "project_type", "lat": "lat", "lon": "lon",
    "latitude": "north", "longitude": "east", "data_updated": "updated_ipds",
    "updatedonmmddyyyy": "updated_other",
}
COUNTS = {
    "substation-projects": {
        "mapped": 8260, "shared_point": 458, "rec_state_conflict": 108, "state_mismatch": 28,
        "district_unclear": 21, "missing_name": 1, "outside_outline": 1,
        "coordinate_conflict": 1, "state_unclear": 1,
    },
}


def build(source, out):
    frame = read_points(source, "substation-projects", FIELDS)
    assert len(frame) == 8879 and not frame.duplicated(["scheme", "record_id"]).any()
    frame["substation"] = frame.substation.str.replace(r"\s+", " ", regex=True)
    frame["project_type"] = frame.project_type.replace({"AUG.": "AUG"})
    ipds = frame.scheme.eq("IPDS")
    for field in ["lat", "lon", "updated_ipds"]:
        assert frame[field].notna().eq(ipds).all()
    for field in ["north", "east", "updated_other"]:
        assert frame[field].notna().eq(~ipds).all()
    stamp = frame.pop("updated_ipds").fillna(frame.pop("updated_other"))
    updated = pd.to_datetime(stamp, unit="ms", utc=True)
    assert updated.eq(updated.dt.normalize()).all()
    frame["record_updated"] = updated.dt.strftime("%Y-%m-%d")
    x = frame.pop("lon").fillna(frame.pop("east"))
    y = frame.pop("lat").fillna(frame.pop("north"))
    sites = place(frame, boundaries(source))
    withhold(sites, np.maximum(abs(x - sites.geometry.x), abs(y - sites.geometry.y)) > 1e-6,
             "coordinate_conflict")
    check_state(sites)
    conflict = state_name(sites.rec_state).ne(state_name(sites.state))
    withhold(sites, conflict.fillna(False), "rec_state_conflict")
    withhold(sites, sites.substation.isna(), "missing_name")
    withhold(sites, sites.geometry.duplicated(keep=False), "shared_point")
    assert sites.loc[sites.map_status.eq("mapped")].geometry.is_unique
    finish(out, "substation-projects", sites, COUNTS["substation-projects"])


if __name__ == "__main__":
    build(*inputs("energy/substation-projects"))
