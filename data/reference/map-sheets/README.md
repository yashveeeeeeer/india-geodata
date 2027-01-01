# Topographic Map Sheet Indexes

Find 4,524 Open Series sheets at 1:50,000, 4,582 National Hydrology Project flood risk sheets at 1:25,000 and 1,430 coalfield sheets at 1:5,000.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/reference-map-sheets/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-coalfields-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-coalfields-lookup.csv) | 1,430 | CSV | 385 KB |
| [cleaned-coalfields.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-coalfields.gpkg.zip) | 1,430 | GeoPackage · ZIP | 173 KB |
| [cleaned-coalfields.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-coalfields.parquet) | 1,430 | GeoParquet | 149 KB |
| [cleaned-flood-risk-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-flood-risk-lookup.csv) | 4,582 | CSV | 1.1 MB |
| [cleaned-flood-risk.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-flood-risk.gpkg.zip) | 4,582 | GeoPackage · ZIP | 217 KB |
| [cleaned-flood-risk.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-flood-risk.parquet) | 4,582 | GeoParquet | 117 KB |
| [cleaned-open-series-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-open-series-lookup.csv) | 4,524 | CSV | 1.1 MB |
| [cleaned-open-series.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-open-series.gpkg.zip) | 4,524 | GeoPackage · ZIP | 231 KB |
| [cleaned-open-series.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/cleaned-open-series.parquet) | 4,524 | GeoParquet | 126 KB |
| [raw-coalfields.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/5k-cmpdi-georef/CMPDI-5k-masked.stac.parquet) | 1,430 | GeoParquet | 388 KB |
| [raw-flood-risk.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/25k-nhp-georef/SOI_NHP_25k.stac.parquet) | 4,582 | GeoParquet | 837 KB |
| [raw-open-series.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/50k-osm-georef/SOI_OSM_50k.stac.parquet) | 4,524 | GeoParquet | 943 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-map-sheets-2027-01/raw-sources.csv) | 3 | CSV | 768 bytes |

## Reading the data

One footprint per catalogue item. The CSV lists the bounding coordinates of each footprint.

Join on series and item_id. The CSV bounds give a quick search area. Use the polygon for clipped coalfield sheets. Flood risk footprints locate maps and do not measure inundation.

## Checks

The Open Series file lacks a usable year for 120 sheets and an edition for 119. These fields stay blank. Sheet 87D_13 falls outside the reference land outline. The index preserves the full map series, including offshore and border areas.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

From the repository root, run the [build script](../../../scripts/release_layers/map_sheets.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/map_sheets.py source output
```

## Sources

- [Topographic Map Sheet Indexes source files](https://github.com/ramSeraph/india_topo_maps/releases/tag/50k-osm-georef)
- [SOI NHP 25k index](https://github.com/ramSeraph/india_topo_maps/releases/tag/25k-nhp-georef)
- [CMPDI-5k-masked index](https://github.com/ramSeraph/india_topo_maps/releases/tag/5k-cmpdi-georef)

## Terms

Survey of India and CMPDI via Indian Open Maps. Credit to the DataMeet community. The maps remain with the publisher. Check the original provider’s terms before reusing imagery.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
