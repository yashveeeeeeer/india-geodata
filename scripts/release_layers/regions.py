"""District area shares for two independent agricultural classifications."""
from html import unescape

import numpy as np
import pandas as pd
import shapely as sh

from layers import csv, districts, export, inputs, read_layer


def label(text):
    for old, new in [("EGO-REGION", "ECO-REGION"), ("PLATU ", "PLATEAU "),
                     ("K ARNATAKA", "KARNATAKA"), ("SUBAUMID", "SUBHUMID"),
                     ("RAYALSEEMA", "RAYALASEEMA"), ("( MALWA )", "(MALWA)")]:
        text = text.replace(old, new)
    return " ".join(unescape(text).split())


def exclusive(layer):
    """Use a common planar subdivision. A face claimed twice belongs to neither class."""
    zones = layer.to_crs(6933)
    original = zones.geometry.to_numpy()
    edges = sh.union_all(sh.boundary(original))
    faces = sh.get_parts(sh.polygonize(sh.get_parts(edges)))
    points = sh.point_on_surface(faces)
    i, face = sh.STRtree(points).query(original, predicate="contains")
    votes = np.bincount(face, minlength=len(faces))
    conflict = faces[votes > 1]
    print("Conflicting area in m2", sh.area(conflict).sum())
    assert 0 < sh.area(conflict).sum() < 140000
    unique = votes[face] == 1
    cleaned = [sh.union_all(faces[face[(i == index) & unique]]) for index in range(len(zones))]
    zones["excluded_m2"] = np.maximum(0, sh.area(original) - sh.area(cleaned))
    zones.geometry = cleaned
    assert zones.is_valid.all() and (zones.excluded_m2 / zones.area < .00001).all()
    assert abs(zones.area.sum() + sh.area(conflict).sum() - sh.union_all(original).area) < 1
    return zones, sh.union_all(conflict)


def build(source, out):
    areas = districts(source).to_crs(6933)
    areas["district_km2"] = areas.area / 1e6
    shares, checks = [], []
    for system, code, name, count in [("climatic", "regioncode", "regionname", 15),
                                       ("ecological", "ae_regcode", "physio_reg", 20)]:
        stem = "agro-" + system
        layer = read_layer(source / f"raw-{stem}.parquet", [code, name])
        assert sorted(layer[code]) == list(range(1, count + 1))
        layer = layer.rename(columns={code: "region_code", name: "source_name"})
        layer["region"] = layer.source_name.map(label)
        layer["system"] = system
        zones, conflict = exclusive(layer)
        zones["area_km2"] = zones.area / 1e6
        layer = zones.to_crs(4326)
        assert not layer.region.str.contains("EGO-REGION|K ARNATAKA|&amp;").any()
        export(out, stem, layer.sort_values("region_code"))

        d, z = sh.STRtree(zones.geometry.to_numpy()).query(areas.geometry.to_numpy(), predicate="intersects")
        parts = sh.intersection(areas.geometry.to_numpy()[d], zones.geometry.to_numpy()[z])
        frame = areas.iloc[d][["state_lgd", "dist_lgd", "stname", "dtname", "district_km2"]].copy()
        frame["system"] = system
        frame["region_code"] = zones.region_code.to_numpy()[z]
        frame["intersection_km2"] = sh.area(parts) / 1e6
        frame = frame[frame.intersection_km2 > 0].copy()
        frame["district_share"] = frame.intersection_km2 / frame.district_km2
        assert not frame.duplicated(["dist_lgd", "region_code"]).any()
        shares.append(frame)
        summary = frame.groupby(["state_lgd", "dist_lgd", "system"], as_index=False).agg(
            district_km2=("district_km2", "first"), covered_km2=("intersection_km2", "sum"),
            covered_share=("district_share", "sum"))
        assert len(summary) == 783 and summary.covered_share.max() <= 1.000000001
        summary["covered_share"] = summary.covered_share.clip(upper=1)
        # An excluded overlap is part of the uncovered fraction.
        lost = areas.intersection(conflict).area / 1e6
        summary["conflict_km2"] = summary.dist_lgd.map(dict(zip(areas.dist_lgd, lost)))
        summary["uncovered_share"] = (1 - summary.covered_share).clip(lower=0)
        summary["below_99_pct"] = summary.covered_share < 0.99
        assert summary.below_99_pct.sum() == 45
        multi = frame[frame.district_share >= .1].groupby("dist_lgd").size().gt(1).sum()
        assert multi == {"ecological": 91, "climatic": 9}[system]
        print(system, len(frame), multi, summary.covered_share.min(), summary.covered_share.max())
        checks.append(summary)
    csv(out, "district-region-shares", pd.concat(shares).sort_values(["dist_lgd", "system", "region_code"]))
    csv(out, "district-region-coverage", pd.concat(checks).sort_values(["dist_lgd", "system"]))


if __name__ == "__main__":
    build(*inputs("economy/agricultural-regions"))
