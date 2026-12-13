"""District means of Copernicus GDO vegetation anomalies on the supplied India grid."""
import argparse
import calendar
import re
from datetime import date
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

import numpy as np
import pandas as pd
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile

from india_release import districts, manifest, table

NAME = re.compile(r"fpanv_m_gdo_(\d{8})_t_(300|310)_([pz]\d{2})\.tif")


def calendar_dates():
    return [date(y, m, day) for y in range(2012, 2027) for m in range(1, 13) for day in (1, 11, 21)
            if date(2012, 1, 21) <= date(y, m, day) <= date(2026, 11, 11)]


def district_cells(frame, shape, transform):
    # Evaluate regions independently. Empty masks stay empty even for very small districts.
    pixels = [np.flatnonzero(geometry_mask([geom], shape, transform, invert=True))
              for geom in frame.geometry]
    counts = np.array([len(p) for p in pixels])
    return np.concatenate(pixels), np.repeat(np.arange(len(frame)), counts), counts


def aggregate(data, pixels, zone, n):
    values = data.ravel()[pixels]
    ok = np.isfinite(values)
    count = np.bincount(zone[ok], minlength=n)
    total = np.bincount(zone[ok], weights=values[ok], minlength=n)
    mean = np.divide(total, count, out=np.full(n, np.nan), where=count > 0)
    return mean, count


def build(source, out):
    out.mkdir(exist_ok=True, parents=True)
    frame = districts().sort_values("district_id").reset_index(drop=True)
    base = frame.drop(columns="geometry")
    sources = sorted(source.glob("ind_fpanv_m_gdo_*_t.zip"))
    if len(sources) != 15:
        raise ValueError("Expected the 15 annual HDX archives")
    panels, index = [], []
    transform = None
    for path in sources:
        with ZipFile(path) as annual:
            if annual.testzip() or "copyright.txt" not in annual.namelist():
                raise ValueError(f"Corrupt or incomplete archive: {path}")
            for name in sorted(t for t in annual.namelist() if t.endswith(".tif")):
                parsed = NAME.fullmatch(name)
                if not parsed:
                    raise ValueError(name)
                stamp, version, revision = parsed.groups()
                start = date.fromisoformat(stamp)
                last = calendar.monthrange(start.year, start.month)[1]
                end = start.replace(day=last if start.day == 21 else start.day + 9)
                if (version == "310") != (start >= date(2026, 7, 1)):
                    raise ValueError("Unexpected GDO product transition")
                with MemoryFile(annual.read(name)) as mem, mem.open() as ds:
                    if ds.crs.to_epsg() != 4326 or ds.shape != (319, 349) or ds.count != 1:
                        raise ValueError(f"Check grid for {name}")
                    if transform is None:
                        transform = ds.transform
                        pixels, zone, base["grid_cells"] = district_cells(frame, ds.shape, transform)
                    if not ds.transform.almost_equals(transform, precision=1e-10):
                        raise ValueError(f"Grid shifted in {name}")
                    data = ds.read(1, masked=True).filled(np.nan)
                mean, count = aggregate(data, pixels, zone, len(frame))
                if np.any(count > base.grid_cells) or not np.isfinite(mean).any():
                    raise ValueError(f"Check valid cells for {name}")
                fields = dict(start_date=start.isoformat(), end_date=end.isoformat(),
                              version="3.1.0" if version == "310" else "3.0.0",
                              provisional=revision.startswith("p"))
                index.append(dict(**fields, archive=path.name, raster=name,
                                  districts_with_data=int((count > 0).sum())))
                panels.append(base.assign(**fields, valid_cells=count, mean_anomaly=mean.round(6)))
    if [row["start_date"] for row in index] != [day.isoformat() for day in calendar_dates()]:
        raise ValueError("Missing, repeated or out-of-order ten-day periods")
    df = pd.concat(panels, ignore_index=True).sort_values(["district_id", "start_date"])
    if df.duplicated(["district_id", "start_date"]).any() or len(df) != len(frame) * len(index):
        raise ValueError("District calendar mismatch")
    table(out / "raster-index.csv", pd.DataFrame(index))
    table(out / "district-fapar.csv.gz", df)
    df.to_parquet(out / "district-fapar.parquet", index=False, compression="zstd")
    pd.testing.assert_frame_equal(pd.read_parquet(out / "district-fapar.parquet"), df.reset_index(drop=True))
    with ZipFile(out / "fapar-india-2012-2026.zip", "w", ZIP_STORED) as bundle:
        for path in sources:
            bundle.write(path, path.name)
    manifest(out, sources, dict(periods=len(index), rows=len(df), valid_rows=int(df.mean_anomaly.count()),
             with_data=df.loc[df.valid_cells.gt(0), "district_id"].nunique(),
             no_cell_centre=int((base.grid_cells == 0).sum()),
             provisional=[r["start_date"] for r in index if r["provisional"]]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
