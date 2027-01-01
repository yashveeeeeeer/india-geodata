"""Check three school lists independently. A school may appear in several lists."""
import pandas as pd
import shapely as sh

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold


FIELDS = {"schcd": "school_code", "schname": "school", "stname": "source_state",
          "dtname": "source_district", "location": "setting", "school_cat": "school_category"}
COUNTS = {
    "tinkering-labs": {"mapped": 3004, "shared_point": 29, "repeat": 21, "multiple_locations": 17,
                      "outside_outline": 2, "district_unclear": 1},
    "eklavya": {"mapped": 95},
    "tribal-welfare": {"mapped": 37122, "shared_point": 1011, "coordinate_conflict": 18,
                      "state_mismatch": 15, "outside_outline": 3, "district_unclear": 2},
}


def build(source, out):
    limits = boundaries(source)
    rosters = {}
    for stem, expected in COUNTS.items():
        fields = FIELDS.copy()
        if stem != "tinkering-labs":
            fields.update(latitude="recorded_lat", longitude="recorded_lon", management="management")
        if stem == "eklavya":
            fields["schcat"] = fields.pop("school_cat")
        if stem == "tribal-welfare":
            del fields["location"]
        frame = read_points(source, stem, fields)
        assert frame.school_code.str.fullmatch(r"\d{11}").all() and frame.school.notna().all()
        rosters[stem] = frame.set_index("school_code").geometry
        conflict = pd.Series(False, index=frame.index)
        if stem != "tinkering-labs":
            x = frame.pop("recorded_lon").astype(float)
            y = frame.pop("recorded_lat").astype(float)
            conflict = (x - frame.geometry.x).abs().gt(1e-6) | (y - frame.geometry.y).abs().gt(1e-6)
        result = place(frame, limits)
        state = result.source_state.str.upper().str.replace(" ", "", regex=False).replace(
            {"ORISSA": "ODISHA", "KERLA": "KERALA"})
        withhold(result, state.ne(result.state.str.replace(" ", "", regex=False)), "state_mismatch")
        withhold(result, conflict, "coordinate_conflict")
        # Repeated codes at different points cannot identify one campus.
        multiple = frame.groupby("school_code").geometry.transform("nunique").gt(1)
        withhold(result, multiple, "multiple_locations")
        unique = frame.drop(columns="source_row")
        withhold(result, unique.duplicated(), "repeat")
        shared = frame.groupby("geometry", sort=False).school_code.transform("nunique").gt(1)
        withhold(result, shared, "shared_point")
        assert result.loc[result.map_status == "mapped", "school_code"].is_unique
        finish(out, stem, result, expected)
    boarding = rosters["eklavya"]
    welfare = rosters["tribal-welfare"]
    overlap = boarding.index.intersection(welfare.index)
    assert len(overlap) == 84
    assert (sh.distance(boarding.loc[overlap].values, welfare.loc[overlap].values) < .00005).all()


if __name__ == "__main__":
    build(*inputs("education/school-programmes"))
