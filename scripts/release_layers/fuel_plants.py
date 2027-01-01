"""Check VEDAS plant locations and index the source entries behind each point."""
import numpy as np

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {
    "ethanol": {"gid": "plant_id", "utilname": "plant", "statename": "source_state",
                "longitude": "lon", "latitude": "lat"},
    "refineries": {"id": "refinery_id", "ppaccompan": "company",
                   "location": "location", "ppacdistri": "source_district"},
}
COUNTS = {
    "ethanol": {"mapped": 304, "repeated_location": 6, "shared_point": 6, "state_mismatch": 3,
               "outside_outline": 1},
    "refineries": {"mapped": 22, "repeated_location": 1},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, fields)
        assert frame.iloc[:, 1].is_unique and frame.notna().all().all()
        sites = place(frame, limits)
        if stem == "ethanol":
            check_state(sites)
            # The geometry rounds both coordinates to four places.
            dx = abs(sites.pop("lon") - sites.geometry.x)
            dy = abs(sites.pop("lat") - sites.geometry.y)
            withhold(sites, np.maximum(dx, dy) > 0.0000500001, "coordinate_conflict")
            key = ["plant", "source_state", "geometry"]
        else:
            key = ["company", "location", "source_district", "geometry"]
        sites["location_row"] = sites.groupby(key, sort=False).source_row.transform("min")
        withhold(sites, sites.source_row.ne(sites.location_row), "repeated_location")
        selected = sites.map_status.eq("mapped")
        shared = sites.loc[selected].geometry.duplicated(keep=False)
        withhold(sites, shared.reindex(sites.index, fill_value=False), "shared_point")
        assert sites.loc[sites.map_status.eq("mapped")].geometry.is_unique
        finish(out, stem, sites, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("energy/fuel-plants"))
