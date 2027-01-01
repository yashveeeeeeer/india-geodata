"""Join the Bhuvan reference grid to the actual CartoDEM raster footprints."""
import numpy as np
import shapely as sh

from layers import country, csv, export, inputs, read_layer


def build(source, out):
    grid = read_layer(source / "raw-grid.parquet", ["ref_1", "sensor"])
    tiles = read_layer(source / "raw-cartodem.parquet", [
        "collection", "id", "assets", "proj:shape", "proj:transform", "proj:code",
    ])
    assert grid.sensor.eq("cdv3_r1").all() and grid.ref_1.nunique() == len(grid) == 543
    assert tiles.collection.eq("cartodem-v3r1-egm2008").all() and tiles.id.nunique() == len(tiles) == 543
    assert tiles["proj:code"].eq("EPSG:4326").all() and (np.stack(tiles["proj:shape"]) == 3600).all()
    grid["key"] = "cdn" + grid.ref_1.str.lower()
    cells = grid.set_index("key").loc[tiles.id].reset_index(drop=True)
    boxes = cells.bounds.to_numpy()
    assert sh.equals(sh.box(*boxes.T), cells.geometry.values).all()
    assert np.allclose(boxes[:, 2:] - boxes[:, :2], 1, rtol=0, atol=1e-8)
    # The nominal one-degree grid is offset from the edge of the pixels.
    bounds = tiles.bounds.to_numpy()
    transform = np.stack(tiles["proj:transform"])
    assert np.allclose(transform[:, [0, 1, 3, 4]], [1 / 3600, 0, 0, -1 / 3600], rtol=0, atol=1e-9)
    assert np.allclose(transform[:, [2, 5]], bounds[:, [0, 3]], rtol=0, atol=1e-7)
    assert np.allclose((bounds - boxes) * 7200, [-1, 1, -1, 1], rtol=0, atol=0.001)
    assert sh.equals(sh.box(*bounds.T), tiles.geometry.values).all()
    frame = tiles[["collection", "id", "geometry"]].rename(columns={"collection": "series", "id": "item_id"})
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    frame["grid_code"] = cells.ref_1
    frame["raster_url"] = tiles.assets.map(lambda a: a["cog"]["href"])
    frame["original_url"] = frame.raster_url.str.replace("/cartodem-30m-v3r1/",
                                                        "/cartodem-30m-v3r1-orig/", regex=False)
    assert frame.original_url.ne(frame.raster_url).all() and frame.original_url.is_unique
    outline = country()
    selected = sh.intersects(outline, tiles.geometry.values)
    assert selected.sum() == 373 and np.array_equal(selected, sh.intersects(outline, cells.geometry.values))
    frame = frame.loc[selected].copy()
    frame.geometry = frame.geometry.map(lambda g: sh.multipolygons([g]))
    export(out, "cartodem", frame)
    lookup = frame.drop(columns="geometry").join(frame.bounds.set_axis(["west", "south", "east", "north"], axis=1))
    csv(out, "cartodem-lookup", lookup)


if __name__ == "__main__":
    build(*inputs("environment/cartodem-index"))
