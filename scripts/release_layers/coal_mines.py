"""Check the December 2020 mine inventory against both state boundaries."""
import pandas as pd

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold


def build(source, out):
    fields = {"SL No.": "mine_no", "Mine Name": "mine", "State/UT Name": "source_state",
              "Coal/Lignite": "fuel", "Type of Mine (OC/UG/Mixed)": "mine_type",
              "Accuracy (exact vs approximate)": "precision",
              "Coal/ Lignite Production (MT) (2019-2020)": "reported_mt"}
    f = read_points(source, "coal-mines", fields)
    assert len(f) == 459 and f.mine_no.is_unique and f.mine_no.notna().all()
    f["reported_mt"] = pd.to_numeric(f.reported_mt, errors="raise")
    assert f.reported_mt.ge(0).all()
    assert f.precision.str.startswith(("Exact", "Approx")).all()
    f["precision"] = f.precision.str.replace(r"^Approx.*", "Approximate", regex=True)
    f["shared_point"] = f.geometry.duplicated(keep=False)
    result = place(f, boundaries(source))
    expected = result.source_state.str.upper().replace({"ORISSA": "ODISHA"})
    withhold(result, expected.ne(result.state.str.upper()), "state_mismatch")
    finish(out, "coal-mines", result, {'mapped': 451, 'state_mismatch': 5,
                                       'outside_outline': 2, 'district_unclear': 1})


if __name__ == "__main__":
    build(*inputs("energy/coal-mines"))
