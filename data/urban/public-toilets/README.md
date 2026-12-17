# Public and Community Toilets

35,365 public toilet records, 20,619 community toilet records and 4,505 urinals. Includes urban local body and ward names where reported.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [public-toilets.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-public-toilets-2026-12/public-toilets.gpkg.zip) | 60,489 | GeoPackage · ZIP | 3.3 MB |
| [public-toilets.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-public-toilets-2026-12/public-toilets.parquet) | 60,489 | GeoParquet | 1.8 MB |

## Reading the data

The type field separates public toilets, community toilets and urinals. The layer includes facilities marked as constructed in the source. It cannot confirm current operating hours, maintenance or access.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

Checked 63,948 entries. Excluded nine unfinished or unclassified works, 424 points outside the geographic checks and 3,026 repeated records.

The country check uses the DataMeet SOI outline. For recognised state labels, the distance check excludes points more than 0.1 degree beyond the state boundary.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Swachh Bharat Mission Urban via Indian Open Maps](https://github.com/ramSeraph/indian_facilities/releases/tag/urban-sanitation)
- [Swachh Bharat Mission Urban](https://sbmurban.org/)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-public-toilets/)
