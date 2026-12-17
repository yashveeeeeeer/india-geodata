"""Census D-03. Place of enumeration and place of last residence both use Total."""
from xml.etree import ElementTree as ET
import zipfile

import geopandas as gpd
import pandas as pd

from layers import inputs, export, csv

DURATIONS = dict(zip([
    "All durations of residence", "Duration of residence less than 1 year",
    "Duration of residence 1-4 years", "Duration of residence 5-9 years",
    "Duration of residence 10 years and above",
], ["all", "under_1", "1_to_4", "5_to_9", "10_plus"]))
REASONS = ["migrants", "work", "business", "education", "marriage",
           "after_birth", "with_household", "other"]
FIELDS = [reason + suffix for reason in REASONS for suffix in ("", "_male", "_female")]


def rows(file):
    # Read only the aggregate rows in the single D-03 worksheet. Origin-specific
    # rows repeat the same migrants. Decode the cell addresses before using them.
    with zipfile.ZipFile(file) as workbook:
        labels = ["".join(e.itertext()).strip()
                  for e in ET.fromstring(workbook.read("xl/sharedStrings.xml"))]
        total = f"<v>{labels.index('Total')}</v>".encode()
        with workbook.open("xl/worksheets/sheet1.xml") as stream:
            tail = b""
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                entries = (tail + chunk).split(b"</row>")
                tail = entries.pop()
                for data in entries:
                    if data[:500].count(total) < 3:
                        continue
                    root = ET.fromstring(data[data.index(b"<row "):] + b"</row>")
                    cells = {cell.get("r").rstrip("0123456789"): cell for cell in root}
                    if not all(k in cells and cells[k].get("t") == "s" for k in "ABCDEFGH"):
                        continue
                    head = [labels[int(cells[k].findtext("v"))] for k in "ABCDEFGH"]
                    if head[4] != "Total" or head[6:] != ["Total", "Total"]:
                        continue
                    assert head[0] == "D0603" and head[5] in DURATIONS
                    values = [int(cells[k].findtext("v")) for k in
                              list("IJKLMNOPQRSTUVWXYZ") + ["A" + c for c in "ABCDEF"]]
                    yield [*head[1:4], DURATIONS[head[5]], *values]


def build(source, out):
    files = sorted(source.glob("raw-??-*.xlsx"))
    assert len(files) == 36
    columns = ["state_code", "district_code", "district", "duration", *FIELDS]
    india, *states = [pd.DataFrame(rows(file), columns=columns) for file in files]
    records = pd.concat(states, ignore_index=True)
    districts = records.loc[records.district_code != "000"].copy()
    key = ["state_code", "district_code"]
    assert len(districts) == 3200 and not districts.duplicated(key + ["duration"]).any()
    assert (districts[FIELDS] >= 0).all().all()
    for name in REASONS:
        assert districts[name].eq(districts[name + "_male"] + districts[name + "_female"]).all()
    for suffix in ("", "_male", "_female"):
        parts = [name + suffix for name in REASONS[1:]]
        assert districts[parts].sum(axis=1).eq(districts["migrants" + suffix]).all()
    grouped = districts.groupby(["state_code", "duration"])[FIELDS].sum()
    for table in (records[records.district_code == "000"], india[india.state_code != "00"]):
        totals = table.set_index(["state_code", "duration"])[FIELDS].sort_index()
        pd.testing.assert_frame_equal(grouped, totals)
    national = india[india.state_code == "00"].set_index("duration")[FIELDS].sort_index()
    pd.testing.assert_frame_equal(grouped.groupby("duration").sum(), national)

    whole = districts[districts.duration == "all"].set_index(key)
    split = districts[districts.duration != "all"]
    residual = whole[FIELDS] - split.groupby(key)[FIELDS].sum()
    assert (residual >= 0).all().all()
    residual["duration"] = "unspecified"
    residual["district"] = whole.district
    detail = pd.concat([split, residual.reset_index()[columns]], ignore_index=True)
    pd.testing.assert_frame_equal(detail.groupby(key)[FIELDS].sum(), whole[FIELDS].sort_index())
    boundaries = gpd.read_file(source / "cleaned-districts-census-2011.zip")
    boundary = boundaries.loc[boundaries.censuscode > 0].copy()
    boundary["state_code"] = boundary.ST_CEN_CD.astype(int).astype(str).str.zfill(2)
    boundary["district_code"] = boundary.censuscode.astype(int).astype(str).str.zfill(3)
    boundary = boundary.rename(columns={"DISTRICT": "boundary_name", "ST_NM": "state"})
    frame = boundary[key + ["boundary_name", "state", "geometry"]].merge(
        whole.drop(columns="duration").reset_index(), on=key, validate="1:1").sort_values(key)
    assert len(frame) == 640 and frame.migrants.sum() == 455787621
    csv(out, "migration", frame.drop(columns="geometry"))
    csv(out, "migration-duration", detail.sort_values(key + ["duration"]))
    export(out, "migration", frame)


if __name__ == "__main__":
    build(*inputs("census/migration"))
