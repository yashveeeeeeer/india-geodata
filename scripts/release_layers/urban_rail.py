"""Station locations, station memberships and line geometry from the OSM extract."""
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, read_layer


def build(source, out):
    common = ["system", "city", "operator", "mode", "as_of", "name", "source", "source_licence"]
    stops = read_layer(source / "raw-rail-stations.parquet",
                       common + ["osm_type", "osm_id", "name_hi", "wikidata", "lines"])
    lines = read_layer(source / "raw-rail-lines.parquet",
                       common + ["ref", "colour", "from", "to", "osm_ids"])
    border = country()
    for frame in [stops, lines]:
        assert frame.as_of.eq("2026-11-17").all() and frame.system.nunique() == 22
        assert frame.is_valid.all() and sh.covers(border, frame.geometry.to_numpy()).all()
    assert lines.osm_ids.is_unique and len(lines) == 54
    assert lines.to_crs(6933).length.gt(0).all()
    assert stops.geom_type.eq("Point").all()
    stops["station_key"] = stops.osm_type + "/" + stops.osm_id.astype(str)
    assert len(stops) == 883 and not stops.duplicated(["station_key", "system"]).any()
    # Wikidata Q130381236 and the Pune Metro station list identify the missing label.
    missing = stops.station_key.eq("node/7944597694") & stops.wikidata.eq("Q130381236")
    assert missing.sum() == 1 and stops.name.isna().equals(missing)
    stops["name_source"] = "OSM extract"
    stops.loc[missing, ["name", "name_source"]] = ["Mandai", "Wikidata Q130381236"]
    by_station = stops.groupby("station_key")
    for field in ["name", "name_hi", "wikidata", "geometry"]:
        assert by_station[field].nunique(dropna=False).le(1).all()
    # Ref 3 and ref 4 share the Delhi Blue Line label. Preserve both routes.
    labels = set(zip(lines.system, lines.name))
    assert labels == {(row.system, label) for row in stops.itertuples() for label in row.lines.split("; ")}
    assert len(lines.loc[lines.system.eq("Delhi Metro") & lines.name.eq("Blue Line")]) == 2
    csv(out, "station-systems", stops[["station_key", "system", "city", "mode", "operator", "lines", "as_of"]])
    cols = ["station_key", "osm_type", "osm_id", "name", "name_hi", "wikidata", "name_source",
            "as_of", "geometry"]
    places = stops.drop_duplicates("station_key")[cols].copy()
    places["systems"] = places.station_key.map(by_station.system.agg(lambda x: " | ".join(sorted(x))))
    places["system_count"] = places.station_key.map(by_station.size())
    assert len(places) == 875 and places.system_count.sum() == len(stops)
    keys = pd.Series(locate(places.geometry.to_numpy(), districts(source)), index=places.index)
    places["state_lgd"] = (keys // 10000).where(keys.ne(0)).astype("Int64")
    places["dist_lgd"] = (keys % 10000).where(keys.ne(0)).astype("Int64")
    assert places.loc[keys.eq(0), "name"].tolist() == ["Vidhan Bhavan"]
    export(out, "rail-stations", places)
    export(out, "rail-lines", lines.rename(columns={"from": "from_stop", "to": "to_stop"}))


if __name__ == "__main__":
    build(*inputs("infrastructure/urban-rail"))
