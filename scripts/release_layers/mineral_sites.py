"""Check mineral occurrence points without inferring grades, reserves or production."""
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import state_name


COMMON = {"id": "record_id", "state": "source_state", "locality": "locality"}
FIELDS = {
    "critical-minerals": {**COMMON, "commodity": "mineral", "longitude": "x", "latitude": "y"},
    "mineral-map": {**COMMON, "commodity": "mineral", "longitude": "x", "latitude": "y",
                    "long": "x2", "long_": "x3", "lat": "y2"},
    "metallogenic": {**COMMON, "mineral_or": "mineral", "metallogen": "belt",
                     "long": "x", "lat": "y"},
}
COUNTS = {
    "critical-minerals": {"mapped": 329, "repeated_mineral_point": 239, "state_unconfirmed": 14,
                         "coordinate_conflict": 4, "outside_outline": 4},
    "mineral-map": {"mapped": 2554, "repeated_mineral_point": 2303, "coordinate_conflict": 436,
                   "missing_mineral": 86, "state_unconfirmed": 76, "outside_outline": 16, "district_unclear": 5},
    "metallogenic": {"mapped": 430, "state_unconfirmed": 45, "repeated_mineral_point": 9,
                    "coordinate_conflict": 6, "district_unclear": 1},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, fields)
        assert frame.record_id.is_unique and frame.record_id.notna().all()
        frame["locality"] = frame.locality.str.replace(r"\s+", " ", regex=True)
        if stem == "mineral-map":
            for col, names in [("x", ["x", "x2", "x3"]), ("y", ["y", "y2"])]:
                assert frame[names].notna().sum(axis=1).eq(1).all()
                frame[col] = frame[names].bfill(axis=1).iloc[:, 0]
            frame = frame.drop(columns=["x2", "x3", "y2"])
        dx = abs(pd.to_numeric(frame.pop("x")) - frame.geometry.x)
        dy = abs(pd.to_numeric(frame.pop("y")) - frame.geometry.y)
        sites = place(frame, limits)
        withhold(sites, (dx > 1e-6) | (dy > 1e-6), "coordinate_conflict")
        names = state_name(sites.source_state).replace({
            "CHATTISGARH": "CHHATTISGARH", "CHATIISGARH": "CHHATTISGARH",
            "MAHARASTRA": "MAHARASHTRA", "UTTARANCHAL": "UTTARAKHAND",
            "UTIARANCHAL": "UTTARAKHAND",
            "CHHATTISHGARH": "CHHATTISGARH", "PONDICHERRY": "PUDUCHERRY",
        })
        # Some source rows put the district of Leh in the state field.
        matches_leh = (names.eq("LEH") & sites.state_lgd.eq(37)
                       & sites.district.str.upper().str.startswith("LEH"))
        mismatch = names.ne(state_name(sites.state)) & ~matches_leh
        withhold(sites, mismatch.fillna(True), "state_unconfirmed")
        withhold(sites, sites.mineral.isna(), "missing_mineral")
        # Keep one point per commodity within each series. Other locality labels
        # and identifiers at that point remain available in the row index.
        chosen = sites.map_status.eq("mapped")
        groups = sites.loc[chosen].groupby(["geometry", "mineral"], sort=False)
        sites["map_row"] = groups.source_row.transform("min").astype("Int64")
        withhold(sites, sites.source_row.ne(sites.map_row), "repeated_mineral_point")
        assert not sites.loc[sites.map_status.eq("mapped")].duplicated(["geometry", "mineral"]).any()
        finish(out, stem, sites, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("environment/mineral-sites"))
