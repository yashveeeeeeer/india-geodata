# Coastal Zone Management Plan Sheet Indexes

Footprints and download links for 1,007 coastal plan sheets at 1:25,000 and 254 sheets of the Goa 2019 plan at 1:4,000.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-coastal-sheets/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-coastal-plan-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-coastal-plan-lookup.csv) | 1,007 | CSV | 258 KB |
| [cleaned-coastal-plan.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-coastal-plan.gpkg.zip) | 1,007 | GeoPackage · ZIP | 173 KB |
| [cleaned-coastal-plan.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-coastal-plan.parquet) | 1,007 | GeoParquet | 165 KB |
| [cleaned-goa-plan-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-goa-plan-lookup.csv) | 254 | CSV | 64 KB |
| [cleaned-goa-plan.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-goa-plan.gpkg.zip) | 254 | GeoPackage · ZIP | 24 KB |
| [cleaned-goa-plan.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/cleaned-goa-plan.parquet) | 254 | GeoParquet | 21 KB |
| [raw-coastal-plan.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/25k-czmp-georef/CZMP_25k.stac.parquet) | 1,007 | GeoParquet | 327 KB |
| [raw-goa-plan.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/4k-goa-2019-czmp-georef/CZMP_2019_Goa_4k.stac.parquet) | 254 | GeoParquet | 77 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coastal-sheets-2027-01/raw-sources.csv) | 2 | CSV | 536 bytes |

## Reading the data

One footprint per catalogue item. The CSV lists the bounding coordinates of each footprint.

Use series and item_id together. Each footprint links to a scan and a georeferenced raster. Sheet outlines can extend offshore. Consult the issuing authority for the applicable plan and legal boundaries.

## Checks

The 1:25,000 series has 969 distinct Open Series codes. State and district editions can have the same code and cover different parts of a sheet. Each edition keeps its own footprint and links.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

From the repository root, run the [build script](../../../scripts/release_layers/coastal_sheets.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/coastal_sheets.py source output
```

## Sources

- [Coastal Zone Management Plan Sheet Indexes source files](https://github.com/ramSeraph/india_topo_maps/releases/tag/25k-czmp-georef)
- [CZMP 2019 Goa 4k index](https://github.com/ramSeraph/india_topo_maps/releases/tag/4k-goa-2019-czmp-georef)

## Terms

Coastal Zone Management Plan authorities and NCESS via Indian Open Maps. Credit to the DataMeet community. The maps remain with the publisher. Check the original provider’s terms before reusing imagery.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
