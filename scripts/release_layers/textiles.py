"""Separate parks, markets and factories in the Ministry of Textiles directory."""
from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {
    "textile-parks": {"objectid": "park_id", "park_name": "park", "park_type": "park_type",
                      "st_name": "source_state", "dist_name": "source_district"},
    "cotton-markets": {"sr_no": "serial", "name_of_th": "source_district", "name_of__2": "market"},
    "cotton-factories": {"sr_no": "serial", "name_of_fa": "factory", "stname": "source_state"},
}
COUNTS = {
    "textile-parks": {"mapped": 73, "state_mismatch": 3},
    "cotton-markets": {"mapped": 535, "shared_point": 157},
    "cotton-factories": {"mapped": 2096, "shared_point": 365, "outside_outline": 3,
                        "district_unclear": 1, "repeat": 1},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, fields)
        result = place(frame, limits)
        if "source_state" in frame:
            check_state(result)
        if stem == "cotton-factories":
            # One factory serial repeats with the same name and position.
            assert set(frame.loc[frame.serial.duplicated(), "serial"]) == {"1437"}
            repeat = frame.drop(columns="source_row").duplicated()
            assert repeat.sum() == 1
            withhold(result, repeat, "repeat")
        else:
            assert frame.iloc[:, 1].is_unique
        remaining = result.loc[result.map_status == "mapped"]
        shared = remaining.geometry.duplicated(keep=False)
        withhold(result, result.index.isin(remaining.index[shared]), "shared_point")
        finish(out, stem, result, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("economy/textiles"))
