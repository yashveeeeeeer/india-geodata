"""Match April 2017 polling station locations to the archived station directory."""
import zipfile

import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {"State": "source_state", "District": "source_district", "AC": "assembly",
          "SCode": "state_code", "ACCode": "assembly_code", "PSNumber": "station_number"}
COUNTS = {
    "polling-2017": {"mapped": 497794, "shared_point": 359300, "ambiguous_station_code": 35008,
                    "state_mismatch": 10298, "outside_outline": 1629, "invalid_station_number": 769,
                    "district_unclear": 397, "state_unclear": 17, "boundary_mismatch": 4, "archive_conflict": 1},
}


def matched(frame, source):
    with zipfile.ZipFile(source / "stations-2017.zip") as archive:
        raw = pd.read_csv(archive.open("out.csv"), dtype=str, keep_default_na=False,
                          usecols=["WebURL", "PSNumber", "Latitude", "Longitude"])
    assert len(raw) == 905315
    codes = raw.WebURL.str.extract(r"\?S=(\w+)&A=([0-9]+)&P=([0-9]+)$")
    codes.columns = ["state_code", "assembly_code", "station_number"]
    codes["state_code"] = codes.state_code.str.upper()
    ok = codes.station_number.eq(raw.PSNumber)
    x = raw.Longitude.astype(float)
    y = raw.Latitude.astype(float)
    # Accept a reversal only where the original pair is impossible for India,
    # the reversed pair agrees with the spatial archive and the state checks pass.
    swap = x.between(5, 38) & y.between(68, 98)
    assert swap.sum() == 53181 and codes.loc[swap, "state_code"].eq("S04").all()
    keys = frame[list(codes)].copy()
    codes["x"] = x.where(~swap, y).round(7)
    codes["y"] = y.where(~swap, x).round(7)
    keys["x"] = frame.geometry.x.round(7)
    keys["y"] = frame.geometry.y.round(7)
    return pd.MultiIndex.from_frame(keys).isin(pd.MultiIndex.from_frame(codes.loc[ok]))


def build(source, out):
    frame = read_points(source, "polling-2017", FIELDS)
    assert len(frame) == 905217 and frame.notna().all().all()
    frame["state_code"] = frame.state_code.str.upper()
    assert frame.state_code.nunique() == 32
    numeric = frame.station_number.str.fullmatch("[0-9]+")
    frame.loc[~numeric, "station_number"] = pd.NA
    confirmed = matched(frame, source)
    sites = place(frame, boundaries(source))
    withhold(sites, ~numeric, "invalid_station_number")
    withhold(sites, ~confirmed, "archive_conflict")
    check_state(sites)
    key = ["state_code", "assembly_code", "station_number"]
    withhold(sites, sites.duplicated(key, keep=False), "ambiguous_station_code")
    withhold(sites, sites.geometry.duplicated(keep=False), "shared_point")
    mapped = sites.loc[sites.map_status.eq("mapped")]
    assert mapped.geometry.is_unique and not mapped.duplicated(key).any()
    finish(out, "polling-2017", sites, COUNTS["polling-2017"])


if __name__ == "__main__":
    build(*inputs("electoral/polling-2017"))
