"""Match the May 2024 JJM archive to unambiguous LGD village polygons."""
import zipfile

import pandas as pd

from layers import csv, districts, export, inputs, polygons, read_layer


def build(source, out):
    with zipfile.ZipFile(source / "raw-jjm.zip") as archive:
        h = pd.read_csv(archive.open("habs.csv"), keep_default_na=False, na_values=[""], usecols=[
            "village_id", "hab_id", "state_name", "village", "num_hh", "num_hh_tap"])
        folder = "lgd_mapping_composed/"
        links = pd.read_csv(archive.open(folder + "mapped_vills.csv"), usecols=[
            "JJM VillageId", "LGD VillageId", "State"]).drop_duplicates()
        retired = set()
        for name in ["urbanised_to_be_deleted_vills.csv", "wrong_entry_to_be_deleted_vills.csv"]:
            retired.update(pd.read_csv(archive.open(folder + name))["JJM VillageId"])
    assert len(h) == 1688609 and h.hab_id.is_unique
    bad = h.loc[~h.num_hh_tap.between(0, h.num_hh), "village_id"]
    assert len(bad) == 29
    h["state_name"] = h.state_name.str.strip().str.upper()
    assert h.groupby("village_id").state_name.nunique().max() == 1
    t = h.groupby("village_id").agg(
        jjm_name=("village", "first"), state=("state_name", "first"),
        habitations=("hab_id", "size"), households=("num_hh", "sum"),
        taps=("num_hh_tap", "sum")).reset_index()
    assert len(t) == 581474
    t = t.loc[(t.households > 0) & ~t.village_id.isin(bad)]
    links = links.rename(columns={"State": "state", "JJM VillageId": "village_id",
                                  "LGD VillageId": "vil_lgd"})
    links["state"] = links.state.str.strip().str.upper()
    links = links.loc[(links.vil_lgd > 0) & ~links.duplicated("vil_lgd", keep=False)
                      & ~links.duplicated("village_id", keep=False)]
    t = t.merge(links, on=["village_id", "state"], validate="1:1")
    t["state"] = t.state.replace({
        "ANDAMAN & NICOBAR ISLANDS": "ANDAMAN & NICOBAR",
        "DADRA & NAGAR HAVELI AND DAMAN & DIU": "DADRA,NAGAR HAVELI,DAMAN & DIU",
    })
    v = read_layer(source / "LGD_Villages.parquet", ["vil_lgd", "dist_lgd", "state_lgd", "vilnam_soi"])
    v = v.loc[v.vil_lgd.gt(0) & ~v.vil_lgd.duplicated(keep=False)]
    layer = v.merge(t, on="vil_lgd", validate="1:1")
    parent = districts(source)[["state_lgd", "dist_lgd", "dtname", "stname"]]
    layer = layer.merge(parent, on=["state_lgd", "dist_lgd"], validate="m:1")
    layer = layer.loc[layer.stname.eq(layer.state)].drop(columns="state")
    assert len(layer) == 481761
    print("Matches flagged for deletion", layer.village_id.isin(retired).sum(), flush=True)
    layer = polygons(layer.loc[~layer.village_id.isin(retired)])
    layer = layer.rename(columns={"village_id": "jjm_id"}).sort_values("vil_lgd")
    for field in ["jjm_name", "vilnam_soi"]:
        layer[field] = layer[field].str.strip()
    assert layer.loc[layer.jjm_id.eq(320201), "jjm_name"].item() == "None"
    assert len(layer) == 481760 and layer.repaired.sum() == 773
    assert not layer.vil_lgd.eq(440980).any()
    layer["households"] = layer.households.astype("int64")
    assert layer.taps.between(0, layer.households).all()
    layer["tap_pct"] = (100 * layer.taps / layer.households).round(6)
    assert layer.vil_lgd.is_unique and layer.jjm_id.is_unique
    print("Totals", len(layer), layer.dist_lgd.nunique(), layer.households.sum(), layer.taps.sum())
    csv(out, "village-taps", layer.drop(columns="geometry"))
    export(out, "village-taps", layer)


if __name__ == "__main__":
    build(*inputs("water/village-taps"))
