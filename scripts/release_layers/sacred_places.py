"""Check Bhuvan ENVIS records of sacred landscapes."""
from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {"id": "record_id", "location": "location", "state": "source_state",
          "category": "category", "nearest_settlement": "settlement",
          "sacred_tank": "tank", "temple": "temple", "latitude": "lat", "longitude": "lon"}
COUNTS = {
    "sacred-places": {"mapped": 956, "shared_point": 25, "state_mismatch": 21, "outside_outline": 4,
                     "district_unclear": 2},
}


def build(source, out):
    frame = read_points(source, "sacred-places", FIELDS)
    assert frame.record_id.is_unique and frame.category.nunique() == 6
    assert frame[["location", "settlement", "tank", "temple"]].notna().any(axis=1).all()
    assert frame.pop("lon").astype(float).eq(frame.geometry.x).all()
    assert frame.pop("lat").astype(float).eq(frame.geometry.y).all()
    sites = place(frame, boundaries(source))
    check_state(sites)
    withhold(sites, sites.geometry.duplicated(keep=False), "shared_point")
    finish(out, "sacred-places", sites, COUNTS["sacred-places"])


if __name__ == "__main__":
    build(*inputs("reference/sacred-places"))
