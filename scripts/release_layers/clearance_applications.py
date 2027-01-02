"""Count PARIVESH proposals separately from the shapes submitted with them."""
import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh

from layers import country, csv, export, inputs, polygons, read_layer


def applications(path):
    fields = {"ID": "application_id", "Proposal Number": "proposal_number",
              "Application Date": "filed", "Proposal Type": "proposal_type",
              "State": "source_state", "District": "source_district",
              "Last Visible Status": "last_status"}
    table = pq.read_table(path, columns=list(fields))
    rows = table.to_pandas().rename(columns=fields)
    rows["filed"] = pd.to_datetime(rows.filed, utc=True).dt.tz_convert("Asia/Kolkata")
    assert rows.application_id.notna().all() and rows.filed.notna().all()
    records = rows.drop_duplicates().copy()
    assert records.application_id.is_unique
    records["source_row"] = records.index + 1
    records["file_code"] = int(path.stem.split("_")[-1])
    records["shape_count"] = records.application_id.map(rows.application_id.value_counts())
    assert records.shape_count.sum() == len(rows)
    # A single submitted area can be retained without choosing among map annotations.
    single = records.index[records.shape_count == 1]
    wkb = pq.read_table(path, columns=["geometry"]).take(single.to_numpy())["geometry"]
    shapes = gpd.GeoSeries(sh.from_wkb(wkb.to_numpy()), index=single, crs=4326)
    return gpd.GeoDataFrame(records, geometry=shapes.reindex(records.index), crs=4326)


def build(source, out):
    paths = sorted(source.glob("raw-Projects_*.parquet"))
    assert len(paths) == 36
    f = pd.concat([applications(path) for path in paths], ignore_index=True)
    assert len(f) == 152972 and f.shape_count.sum() == 4525571
    for c in ["application_id", "proposal_number", "proposal_type", "last_status",
              "source_state", "source_district"]:
        f[c] = f[c].str.strip().replace(["", "-", "NA", "N/A", "NULL"], pd.NA)
    for c in ["application_id", "proposal_number"]:
        assert f[c].notna().all() and f[c].is_unique
    f["filed"] = f.filed.dt.strftime("%Y-%m-%d")
    f["proposal_type"] = f.proposal_type.replace({"Expanstion": "Expansion"})
    f["source_state"] = f.source_state.str.upper().replace({
        "DADAR & NAGAR HAVELI": "THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU"})
    assert f.groupby("file_code").source_state.nunique().eq(1).all()
    f["map_status"] = "multiple_shapes"
    f.loc[f.shape_count == 1, "map_status"] = "no_single_polygon"
    areas = f.geom_type.isin(["Polygon", "MultiPolygon"])
    f.loc[areas, "map_status"] = "geometry_unclear"
    mapped = polygons(f.loc[areas])
    states = read_layer(source / "cleaned-SOI_States.parquet", ["State_LGD"])
    states = states.loc[states.State_LGD > 0].set_index("State_LGD")
    assert states.index.is_unique and set(f.file_code) == set(states.index)
    sh.prepare(states.geometry.to_numpy())
    geo = mapped.geometry.to_numpy()
    accepted = (sh.covers(states.loc[mapped.file_code].geometry.to_numpy(), geo)
                & sh.covers(country(), geo) & (mapped.to_crs(6933).area > 0))
    f.loc[mapped.index, "map_status"] = "outside_or_crosses_state"
    mapped = mapped.loc[accepted].copy()
    f.loc[mapped.index, "map_status"] = "mapped"
    print(f.map_status.value_counts(), mapped.repaired.sum(), f.filed.min(), f.filed.max())
    csv(out, "clearance-applications-index", f.drop(columns="geometry"))
    export(out, "clearance-applications", mapped.drop(columns="map_status"))


if __name__ == "__main__":
    build(*inputs("environment/clearance-applications"))
