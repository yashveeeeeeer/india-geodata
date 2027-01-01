"""Archived DDA plan polygons. Exclude unresolved land use and location conflicts."""
import numpy as np
import shapely as sh

from checked_areas import areas, overlaps, publish
from layers import inputs, read_layer


def build(source, out):
    frame = areas(source, "delhi-land-use", {
        "fid": "plan_id", "zone": "zone", "use_zones": "use_code",
        "luse2041": "land_use", "usepremise": "premise", "issues": "source_issue",
    }, 4722, 8)
    assert frame.plan_id.is_unique and frame.map_status.eq("mapped").all()
    assert frame.land_use.nunique() == 10 and frame.land_use.notna().all()
    states = read_layer(source / "cleaned-SOI_States.parquet", ["State_LGD"])
    delhi = states.loc[states.State_LGD.eq(7)].geometry.union_all()
    interior = frame.representative_point().to_numpy()
    frame.loc[~sh.contains(delhi, interior), "map_status"] = "check_boundary"
    frame.loc[frame.source_issue.notna(), "map_status"] = "source_issue"
    left, right = overlaps(frame)
    positions = np.r_[left, right]
    assert set(frame.plan_id.iloc[positions]) == {328, 1592}
    frame.loc[positions, "map_status"] = "conflicting_use"
    assert frame.map_status.value_counts().to_dict() == {
        "mapped": 4638, "source_issue": 66, "check_boundary": 16, "conflicting_use": 2,
    }
    publish(out, "delhi-land-use", frame)


if __name__ == "__main__":
    build(*inputs("urban/delhi-land-use"))
