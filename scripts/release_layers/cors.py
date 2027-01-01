"""Check the Survey of India station directory against both boundary editions."""
from layers import inputs
from point_index import boundaries, finish, place, read_points


def build(source, out):
    fields = {"corsid": "station_id", "site_name": "site", "state": "source_state"}
    frame = read_points(source, "cors", fields)
    assert frame.station_id.is_unique and frame.station_id.str.fullmatch(r"\d{5}[A-Z]\d{3}").all()
    assert frame.site.notna().all() and frame.geometry.is_unique
    stations = place(frame, boundaries(source))
    # The directory label differs from the geographic state for these stations.
    by_id = stations.set_index("station_id")
    for code, state in {"50451A001": 31, "60011A002": 34, "50768A001": 17}.items():
        assert by_id.loc[code, "state_lgd"] == state and by_id.loc[code, "map_status"] == "mapped"
    finish(out, "cors", stations, {"mapped": 1030, "outside_outline": 1, "district_unclear": 4})


if __name__ == "__main__":
    build(*inputs("reference/cors"))
