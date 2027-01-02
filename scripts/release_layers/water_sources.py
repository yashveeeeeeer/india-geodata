"""Match water source points to the JJM village, LGD village and geographic district."""
import numpy as np
import pandas as pd
import shapely as sh

from layers import inputs, read_layer
from point_index import boundaries, finish, place, withhold


COUNTS = {
    "water-sources": {"mapped": 326317, "outside_village": 162085, "village_unconfirmed": 71498,
                     "shared_point": 26741, "district_conflict": 9087, "outside_outline": 265,
                     "district_unclear": 38, "state_unclear": 4, "boundary_mismatch": 2},
}


def build(source, out):
    raw = read_layer(source / "raw-water-sources.parquet", [
        "vill_id", "vill_lgd_code", "hab_id", "fac_cat", "fac_class", "orig_location",
    ])
    raw.insert(0, "source_row", np.arange(1, len(raw) + 1))
    frame = raw.loc[raw.fac_cat.eq("water_source")].drop(columns="fac_cat").reset_index(drop=True)
    assert len(raw) == 1431977 and len(frame) == 596037 and frame.fac_class.nunique() == 6
    del raw
    frame = frame.rename(columns={
        "vill_id": "jjm_id", "vill_lgd_code": "vil_lgd", "hab_id": "habitation_id",
        "fac_class": "source_type",
    })
    for field in ["jjm_id", "vil_lgd", "habitation_id"]:
        assert frame[field].str.fullmatch("[0-9]+").all()
    # The water records use latitude / longitude. Exclude the other facility formats.
    coords = frame.pop("orig_location").str.split("/", expand=True).astype(float)
    assert coords.shape[1] == 2
    assert np.allclose(coords[0], frame.geometry.y, atol=1e-6, rtol=0)
    assert np.allclose(coords[1], frame.geometry.x, atol=1e-6, rtol=0)
    sites = place(frame, boundaries(source))
    withhold(sites, sites.geometry.duplicated(keep=False), "shared_point")
    villages = read_layer(source / "cleaned-village-taps.parquet",
                          ["jjm_id", "vil_lgd", "state_lgd", "dist_lgd"])
    assert villages.vil_lgd.is_unique and villages.jjm_id.is_unique
    ref = villages.set_index("vil_lgd").reindex(sites.vil_lgd.astype(int)).reset_index(drop=True)
    withhold(sites, ref.jjm_id.isna() | sites.jjm_id.astype(int).ne(ref.jjm_id), "village_unconfirmed")
    withhold(sites, sites.dist_lgd.ne(ref.dist_lgd) | sites.state_lgd.ne(ref.state_lgd), "district_conflict")
    inside = sh.contains(ref.geometry.to_numpy(), sites.geometry.to_numpy())
    withhold(sites, ~inside, "outside_village")
    assert sites.loc[sites.map_status.eq("mapped")].geometry.is_unique
    finish(out, "water-sources", sites, COUNTS["water-sources"])


if __name__ == "__main__":
    build(*inputs("water/water-sources"))
