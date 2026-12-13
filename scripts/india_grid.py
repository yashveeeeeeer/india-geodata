"""Read aligned 10-degree India tiles and weight pixel centres by WGS84 cell area."""
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.features import geometry_mask, geometry_window, rasterize
from rasterio.windows import Window

from india_release import districts, outline

TILES = [(60, 30), (70, 10), (70, 20), (70, 30), (70, 40), (80, 20), (80, 30),
         (80, 40), (90, 10), (90, 20), (90, 30)]


def cell_km2(transform, height):
    """Integrate the ellipsoidal surface between two latitudes and longitudes."""
    e = np.sqrt(1 - (1 - 1 / 298.257223563) ** 2)
    lat = transform.f + np.arange(height + 1) * transform.e
    sine = np.sin(np.deg2rad(lat))
    area = sine / (1 - (e * sine) ** 2) + np.arctanh(e * sine) / e
    factor = 6378.137 ** 2 * (1 - e ** 2) * np.deg2rad(transform.a) / 2
    return -factor * np.diff(area)


class IndiaGrid:
    def __init__(self):
        self.outline = outline()
        self.frame = districts().sort_values("district_id").reset_index(drop=True)
        self.shapes = self.frame.geometry.to_numpy()
        self.tree = shapely.STRtree(self.shapes)
        self.frame["grid_id"] = np.arange(1, len(self.frame) + 1)

    def blocks(self, x, y, paths, target=None):
        with ExitStack() as stack:
            grids = [stack.enter_context(rasterio.open(path)) for path in paths]
            for grid in grids:
                if (grid.shape != (40000, 40000) or grid.count != 1 or grid.crs.to_epsg() != 4326
                        or grid.dtypes[0] != "uint8" or not np.allclose(grid.bounds, (x, y-10, x+10, y),
                                                                          rtol=0, atol=1e-8)
                        or not grid.transform.almost_equals(grids[0].transform)):
                    raise ValueError(grid.name)
            base = grids[0]
            region = self.outline.intersection(shapely.box(x, y - 10, x + 10, y))
            bounds = geometry_window(base, [region])
            if target:
                dest = stack.enter_context(rasterio.open(
                    target, "w", driver="GTiff", crs=base.crs, transform=base.window_transform(bounds),
                    count=len(paths), width=bounds.width, height=bounds.height, dtype="uint8",
                    nodata=255, tiled=True, blockxsize=512, blockysize=512, compress="DEFLATE",
                    zlevel=4, interleave="band", bigtiff="IF_SAFER"))
                for i, path in enumerate(paths, 1):
                    dest.set_band_description(i, Path(path).stem.split("_")[0])
            for start in range(0, bounds.height, 512):
                h = min(512, bounds.height - start)
                win = Window(bounds.col_off, bounds.row_off + start, bounds.width, h)
                trans = base.window_transform(win)
                box = shapely.box(*base.window_bounds(win))
                shape = (h, bounds.width)
                inside = geometry_mask([region], shape, trans, invert=True)
                # Draw higher codes last when district boundaries overlap.
                indexes = sorted(self.tree.query(box))
                if indexes:
                    labels = rasterize([(self.shapes[i], int(i + 1)) for i in indexes], out_shape=shape,
                                       transform=trans, dtype="uint16")
                    labels[~inside] = 0
                else:
                    labels = np.zeros(shape, dtype="uint16")
                values = [grid.read(1, window=win) for grid in grids]
                if target:
                    for i, v in enumerate(values, 1):
                        v[~inside] = 255
                        dest.write(v, i, window=Window(0, start, bounds.width, h))
                yield labels, cell_km2(trans, h), values

    def result(self):
        return self.frame.drop(columns="grid_id").copy()


def area_by_code(labels, area, codes, bins, keep):
    """Accumulate by district and class. Grid ID zero is outside the mapped districts."""
    r, c = np.nonzero(keep & (labels > 0))
    key = labels[r, c].astype(np.int32) * bins + codes[r, c]
    return np.bincount(key, weights=area[r], minlength=641*bins).reshape(641, bins)[1:]
