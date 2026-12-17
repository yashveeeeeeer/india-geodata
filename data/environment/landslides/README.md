# Landslide Inventory (GSI)

30,842 Geological Survey of India records at 28,414 locations. Includes reported triggers, geology, movement type and district.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [landslides.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-landslides-2026-12/landslides.gpkg.zip) | 30,842 | GeoPackage · ZIP | 2.0 MB |
| [landslides.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-landslides-2026-12/landslides.parquet) | 30,842 | GeoParquet | 1.0 MB |

## Reading the data

Use objectid to identify a record. A site can have more than one entry. The repeat_slide_no field marks slide numbers used more than once. The points show reported occurrences and do not measure landslide probability.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

All 30,842 object IDs are distinct. The records occupy 28,414 coordinates inside the India outline.

The country check uses the DataMeet SOI outline.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [GSI landslide inventory via Indian Open Maps](https://github.com/ramSeraph/india_natural_disasters/releases/tag/landslides)
- [Bhukosh](https://bhukosh.gsi.gov.in/)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-landslides/)
