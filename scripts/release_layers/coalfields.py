"""Coal blocks and basinal areas in the National Geoscience Data Repository."""
import numpy as np

from checked_areas import areas, overlaps, publish
from layers import inputs


def build(source, out):
    blocks = areas(source, "coal-blocks", {
        "gid": "block_id", "block_name": "block", "cf_name": "coalfield",
        "category": "category", "status": "exploration",
    }, 1060, 15)
    basins = areas(source, "coal-basins", {
        "gid": "basin_id", "coalfiled": "coalfield", "origin": "origin",
    }, 62, 5)
    assert blocks.block_id.is_unique and basins.basin_id.is_unique
    for stem, frame, pairs in [("coal-blocks", blocks, 281), ("coal-basins", basins, 5)]:
        assert frame.map_status.eq("mapped").all()
        left, right = overlaps(frame)
        assert len(left) == pairs
        frame["overlap"] = np.bincount(np.r_[left, right], minlength=len(frame)) > 0
        publish(out, stem, frame)


if __name__ == "__main__":
    build(*inputs("energy/coalfields"))
