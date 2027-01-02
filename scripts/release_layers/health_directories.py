"""Keep NHP registers separate and remove administrative contact fields."""
from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold
from site_states import check_state


FIELDS = {
    "nin-facilities": {"srno": "serial", "health_facility_name": "facility", "facility_type": "kind",
                       "state_name": "source_state", "district_name": "source_district"},
    "nhp-hospitals": {"Sr_No": "serial", "Hospital_Name": "facility", "Hospital_Category": "category",
                      "State": "source_state", "District": "source_district"},
    "blood-banks": {"id": "serial", "h_name": "facility", "category": "category",
                    "state": "source_state", "district": "source_district"},
}
COUNTS = {
    "nin-facilities": {"mapped": 134069, "shared_point": 29371, "state_mismatch": 2242,
                      "outside_outline": 582, "district_unclear": 179, "name_missing": 13, "state_unclear": 6},
    "nhp-hospitals": {"shared_point": 5425, "mapped": 4501, "state_mismatch": 679, "outside_outline": 233,
                     "district_unclear": 5},
    "blood-banks": {"mapped": 877, "shared_point": 16, "state_mismatch": 3, "outside_outline": 1},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, fields)
        assert frame.serial.notna().all() and frame.serial.is_unique
        if "category" in frame:
            # Unknown categories occur as 0 in one list and NA in the other.
            frame["category"] = frame.category.mask(frame.category.isin(["0", "NA"]))
        # Match exact markers. Nan is a facility in Hapur.
        frame["facility"] = frame.facility.mask(frame.facility.isin(["0", "-", "NA", "N/A"]))
        frame["source_district"] = frame.source_district.mask(frame.source_district.isin(["NA", r"\N"]))
        if stem == "nin-facilities":
            assert {140174, 118744, 67523}.issubset(frame.serial)
            assert frame.loc[frame.serial.eq(140174), "facility"].item() == "Nan"
            assert frame.loc[frame.serial.eq(118744), "facility"].isna().all()
            assert frame.loc[frame.serial.eq(67523), "source_district"].isna().all()
        if stem == "blood-banks":
            assert frame.source_district.isna().sum() == 25
        sites = place(frame, limits)
        check_state(sites)
        if stem == "blood-banks":
            # The 2015 list predates the separation of Ladakh from Jammu and Kashmir.
            historic = (sites.source_state.eq("Jammu and Kashmir") & sites.state.eq("LADAKH")
                        & sites.source_district.isin(["Kargil", "Ladakh"])
                        & sites.map_status.eq("state_mismatch"))
            assert set(sites.loc[historic, "serial"]) == {"760", "769"}
            sites.loc[historic, "map_status"] = "mapped"
        withhold(sites, sites.facility.isna(), "name_missing")
        withhold(sites, sites.geometry.duplicated(keep=False), "shared_point")
        assert sites.loc[sites.map_status == "mapped", "geometry"].is_unique
        finish(out, stem, sites, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("healthcare/health-directories"))
