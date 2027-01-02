"""Check the Department of Food and Public Distribution shop locations."""
import numpy as np

from layers import inputs
from point_index import boundaries, finish, place, read_points, withhold


def build(source, out):
    fields = {"objectid": "feature_id", "statecode": "source_state_code", "fpscode": "shop_code",
              "state_lgd": "reported_state_lgd", "latitude": "lat", "longitude": "lon"}
    f = read_points(source, "fair-price-shops", fields)
    assert len(f) == 423738 and f.feature_id.is_unique and f.shop_code.notna().all()
    # The source attributes are scaled by 100. Keep the more precise geometry.
    assert np.allclose(f.geometry.x, f.pop("lon") / 100, atol=0.00000051, rtol=0)
    assert np.allclose(f.geometry.y, f.pop("lat") / 100, atol=0.00000051, rtol=0)
    f["shared_point"] = f.geometry.duplicated(keep=False)
    conflict = f.duplicated(["source_state_code", "shop_code"], keep=False)
    assert conflict.sum() == 2
    result = place(f, boundaries(source))
    withhold(result, conflict, "conflicting_villages")
    withhold(result, result.state_lgd.ne(result.reported_state_lgd), "state_mismatch")
    finish(out, "fair-price-shops", result, {"mapped": 423204, "district_unclear": 267,
                                              "outside_outline": 262, "state_unclear": 2,
                                              "conflicting_villages": 2, "boundary_mismatch": 1})


if __name__ == "__main__":
    build(*inputs("economy/fair-price-shops"))
