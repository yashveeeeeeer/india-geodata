"""Build the point register of Special Economic Zones from PM GatiShakti."""
from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {"sr_no": "serial", "state": "source_state", "name": "name", "location": "location",
          "type_sez": "sector", "category": "category", "latitude": "y", "longitude": "x"}
COUNTS = {
    "economic-zones": {"mapped": 350, "coordinate_conflict": 24, "state_mismatch": 2},
}


def build(source, out):
    frame = read_points(source, "economic-zones", FIELDS)
    assert frame.serial.is_unique and frame.serial.notna().all()
    bad_x = (frame.pop("x").astype(float) - frame.geometry.x).abs() > 1e-6
    bad_y = (frame.pop("y").astype(float) - frame.geometry.y).abs() > 1e-6
    assert (bad_x | bad_y).sum() == 24
    zones = place(frame, boundaries(source))
    withhold(zones, bad_x | bad_y, "coordinate_conflict")
    check_state(zones)
    # Several records can identify different sectors on the same site.
    zones["shared_point"] = zones.geometry.duplicated(keep=False)
    assert not zones.duplicated(["geometry", "name", "location", "sector"]).any()
    finish(out, "economic-zones", zones, COUNTS["economic-zones"])


if __name__ == "__main__":
    build(*inputs("economy/economic-zones"))
