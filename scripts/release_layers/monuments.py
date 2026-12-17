"""Keep the Wikidata register and Bhuvan features in separate identifier systems."""
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, polygons, read_layer


def normal(text):
    return text.str.upper().str.replace("&", "AND").str.replace("[^A-Z]", "", regex=True)


def locate_records(frame, areas, outline):
    g = frame.geometry.to_numpy()
    keys = locate(sh.point_on_surface(g), areas)
    frame["state_lgd"] = keys // 10000
    frame["dist_lgd"] = keys % 10000
    frame["map_state"] = frame.dist_lgd.map(dict(zip(areas.dist_lgd, areas.stname)))
    frame["map_district"] = frame.dist_lgd.map(dict(zip(areas.dist_lgd, areas.dtname)))
    st = normal(frame.state)
    alias = st.replace({"CHHATISGARH": "CHHATTISGARH",
                        "DADRAANDNAGARHAVELIANDDAMANANDDIU": "DADRANAGARHAVELIDAMANANDDIU"})
    agrees = alias.eq(normal(frame.map_state))
    fix = pd.Series("", index=frame.index)
    fix.loc[agrees & st.ne(alias)] = "state_spelling"
    # Older references use the former state. Confirm the location independently.
    if "mon_num" in frame:
        west = (st.eq("SIKKIM") & frame.mon_num.str.startswith("KOLWB", na=False)
                & frame.asicircle.eq("Kolkata Circle") & frame.state_lgd.eq(19))
        fix.loc[west] = "west_bengal"
        district = normal(frame.district)
        leh = (district.isin(["LEH", "KARGIL"]) | frame.asicircle.eq("Leh Mini Circle"))
        # Some Bhuvan boundaries repeat a circle's state in place of the site state.
        overrides = {
            ("GUJARAT", 38): ["MOTIDAMAN", "NANIDAMAN", "DIU"],
            ("TAMILNADU", 34): ["KARAIKAL", "PUDUCHERRYUT", "PONDICHERRY"],
            ("ASSAM", 14): ["BISHENPUR"],
            ("ASSAM", 17): ["JAINTIAHILL", "EKHASIHILLS"],
            ("ASSAM", 15): ["CHAMPHAI"],
            ("ASSAM", 16): ["GOMITI", "SOUTHTRIPURA", "SEPAHIJALA"],
            ("ANDHRAPRADESH", 36): ["MEDAK", "RANGAREDDY"],
        }
        for (label, state), names in overrides.items():
            verified = st.eq(label) & frame.state_lgd.eq(state) & district.isin(names)
            fix.loc[verified] = "district_and_location"
    else:
        leh = frame.location.eq("Leh district")
    fix.loc[st.eq("JAMMUANDKASHMIR") & frame.state_lgd.eq(37) & leh] = "ladakh"
    frame["correction"] = fix
    frame["status"] = np.select(
        [~sh.covers(outline, g), keys == 0, ~agrees & fix.eq("")],
        ["outside_outline", "district_unresolved", "state_mismatch"], "accepted")
    frame.loc[frame.status.ne("accepted"), "correction"] = ""
    return frame


def register(source, out, areas, outline):
    raw = read_layer(source / "raw-monuments.parquet",
                     ["wikidata", "asi_id", "name", "location", "state", "mapped", "why_unmapped"])
    assert raw.wikidata.is_unique and len(raw) == 3957
    assert raw.asi_id.nunique() == 3899 and raw.mapped.equals(raw.geometry.notna())
    raw["shared_asi_id"] = raw.asi_id.duplicated(False)
    result = locate_records(raw.loc[raw.mapped].copy(), areas, outline)
    mapped = result.loc[result.status.eq("accepted")].copy()
    mapped["shared_location"] = mapped.geometry.duplicated(False)
    directory = raw.drop(columns=["geometry", "mapped"]).merge(
        result[["wikidata", "status"]], how="left", on="wikidata", validate="1:1")
    directory["status"] = directory.status.fillna("no_coordinates")
    print("Register", directory.status.value_counts().to_dict())
    directory = directory.merge(mapped[["wikidata", "map_state", "map_district", "correction"]],
                                how="left", on="wikidata", validate="1:1")
    csv(out, "monument-register", directory.rename(columns={"state": "source_state"}))
    mapped = mapped.rename(columns={"state": "source_state"})
    export(out, "monument-locations", mapped.drop(columns=["mapped", "why_unmapped"]))


def bhuvan(source, out, areas, outline, boundaries):
    name = "bhuvan-boundaries" if boundaries else "bhuvan-sites"
    fields = ["id", "gid", "state", "district", "location", "asicircle", "mon_num"]
    fields += ["name", "mon_name", "boundary_type"] if boundaries else ["monumentna", "pb_name"]
    data = read_layer(source / ("raw-" + name + ".parquet"), fields)
    data = data.rename(columns={"name": "site_ref", "mon_name": "monument",
                                "monumentna": "monument", "pb_name": "site_ref"})
    if not boundaries:
        data["boundary_type"] = "site"
    assert data.id.is_unique
    log = data.drop(columns="geometry").copy()
    log["status"] = "line"
    if boundaries:
        good = data.geom_type.isin(["Polygon", "MultiPolygon"])
        assert (~good).sum() == 31 and (~data.is_valid).sum() == 53
        log.loc[good, "status"] = "failed_repair"
        data = polygons(data.loc[good])
    else:
        assert data.geom_type.eq("Point").all() and data.is_valid.all()
        data["repaired"] = False
    data = locate_records(data, areas, outline)
    log.loc[data.index, "status"] = data.status
    log["correction"] = data.correction
    clean = data.loc[data.status.eq("accepted")].copy()
    # Preserve one record per site label and location. Identical boundaries
    # within one class share a feature, with each source ID in the index.
    clean["shape"] = sh.to_wkb(sh.normalize(clean.geometry.to_numpy()))
    labels = ["shape", "boundary_type"]
    if not boundaries:
        labels.extend(["mon_num", "monument", "location"])
    clean["feature_id"] = clean.groupby(labels, dropna=False, sort=False).id.transform("min")
    log["feature_id"] = clean.feature_id
    log.loc[clean.index[clean.feature_id.ne(clean.id)], "status"] = "same_feature"
    clean["source_rows"] = clean.feature_id.map(clean.feature_id.value_counts())
    log["map_state"] = clean.map_state
    log["map_district"] = clean.map_district
    clean = clean.loc[clean.feature_id.eq(clean.id)].copy()
    clean["shared_location"] = clean.duplicated("shape", False)
    if not boundaries:
        assert log.correction.eq("west_bengal").sum() == 144
        assert clean.loc[clean.mon_num.eq("KOLSK136"), "state_lgd"].eq(11).all()
    print(name, log.status.value_counts().to_dict(), log.correction.value_counts().to_dict())
    print(clean.boundary_type.value_counts().to_dict(), "repairs", clean.repaired.sum())
    result = clean.drop(columns=["shape", "id", "status"])
    if boundaries:
        # Names and codes can vary among records for the same boundary.
        result = result[["feature_id", "boundary_type", "state_lgd", "dist_lgd", "map_state",
                         "map_district", "source_rows", "repaired", "geometry"]]
    source_labels = {"state": "source_state", "district": "source_district"}
    export(out, name, result.rename(columns=source_labels))
    return log.rename(columns=source_labels)


if __name__ == "__main__":
    source, out = inputs("reference/monuments")
    areas, outline = districts(source), country()
    register(source, out, areas, outline)
    index = pd.concat([bhuvan(source, out, areas, outline, False),
                       bhuvan(source, out, areas, outline, True)], ignore_index=True)
    assert len(index) == 14289 and index.id.is_unique
    csv(out, "bhuvan-index", index)
