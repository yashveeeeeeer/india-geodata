"""Check the two West Bengal AMRUT sanitation point directories."""
import shapely as sh

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold


COMMON = {"ULB_Code": "ulb_code", "Ward_No": "ward", "Locality": "locality"}
FIELDS = {
    "community-toilets": {**COMMON, "CT_Pnt_ID": "point_id", "Type": "kind"},
    "waste-collection": {**COMMON, "GC_Pnt_ID": "point_id", "Garb_Type": "material"},
}
COUNTS = {
    "community-toilets": {"mapped": 1842, "repeated_id": 94, "shared_point": 6, "state_mismatch": 1},
    "waste-collection": {"mapped": 7030, "shared_point": 319, "repeated_id": 100, "state_mismatch": 1,
                        "district_unclear": 1},
}


def build(source, out):
    limits = boundaries(source)
    for stem, fields in FIELDS.items():
        frame = read_points(source, stem, fields)
        assert frame.geom_type.eq("MultiPoint").all()
        assert (sh.get_num_geometries(frame.geometry.values) == 1).all()
        frame.geometry = sh.get_geometry(frame.geometry.values, 0)
        assert frame.point_id.str.len().eq(14).all()
        frame["ward"] = frame.ward.astype("Int64").where(frame.ward.gt(0))
        if stem == "community-toilets":
            frame["kind"] = frame.kind.replace({"Eco friendly": "Eco-friendly", "Eco-Friendly": "Eco-friendly"})
        else:
            frame["material"] = frame.material.replace({"Domastic": "Domestic"})
            allowed = ["Mixed", "Domestic", "Household", "Construction", "Commercial", "Biomedical"]
            frame["material"] = frame.material.where(frame.material.isin(allowed))
        # Some IDs occur twice with identical attributes and positions.
        assert frame.drop(columns="source_row").drop_duplicates().point_id.is_unique
        sites = place(frame, limits)
        withhold(sites, sites.state_lgd.ne(19), "state_mismatch")
        repeated = sites.point_id.duplicated()
        withhold(sites, repeated, "repeated_id")
        shared = sites.loc[~repeated].geometry.duplicated(keep=False)
        withhold(sites, shared.reindex(sites.index, fill_value=False), "shared_point")
        assert sites.loc[sites.map_status.eq("mapped")].geometry.is_unique
        finish(out, stem, sites, COUNTS[stem])


if __name__ == "__main__":
    build(*inputs("urban/bengal-sanitation"))
