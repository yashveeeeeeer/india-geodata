# Metro and Regional Rapid Transit

875 station locations and 54 lines across 22 metro and regional rapid transit systems. A separate table links stations to the systems and lines they serve.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-rail-lines.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/cleaned-rail-lines.gpkg.zip) | 54 | GeoPackage · ZIP | 357 KB |
| [cleaned-rail-lines.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/cleaned-rail-lines.parquet) | 54 | GeoParquet | 435 KB |
| [cleaned-rail-stations.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/cleaned-rail-stations.gpkg.zip) | 875 | GeoPackage · ZIP | 71 KB |
| [cleaned-rail-stations.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/cleaned-rail-stations.parquet) | 875 | GeoParquet | 53 KB |
| [cleaned-station-systems.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/cleaned-station-systems.csv) | 883 | CSV | 81 KB |
| [raw-rail-lines.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/raw-rail-lines.parquet) | 54 | GeoParquet | 380 KB |
| [raw-rail-stations.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-rail-2026-12/raw-rail-stations.parquet) | 883 | GeoParquet | 60 KB |

## Reading the data

Use station_key to join stations to the 883 station and system records. A shared station appears once on the map. The lines field lists source line names within a system. Delhi Metro has two Blue Line routes with different references. The source does not distinguish these branches at each station.

The map represents OpenStreetMap objects in the 17 November 2026 extract. A station complex can contain several objects. The extract does not give service frequency or opening dates.

## Checks

All 54 route geometries have positive length. Every station line name matches a line in the same system. We checked the eight shared station objects before combining their locations. The missing label for Pune node 7944597694 was restored as Mandai using its Wikidata identifier and the Pune Metro route. Vidhan Bhavan remains on the map with blank district and state codes because the reference districts gave no unique match.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/urban_rail.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/urban_rail.py source output
```

## Sources

- [Metro and RRTS stations](https://bharatlas.com/view/urban_rail_stations)
- [Metro and RRTS routes](https://bharatlas.com/view/urban_rail_lines)
- [Mandai station](https://www.wikidata.org/wiki/Q130381236)
- [Pune Metro route](https://punemetrorail.org/project-profile?lang=en-US)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

© OpenStreetMap contributors, ODbL 1.0. Metro and RRTS extracts via bharatlas. Station name from Wikidata. Boundary checks use LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://www.openstreetmap.org/copyright)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infrastructure-urban-rail/)
