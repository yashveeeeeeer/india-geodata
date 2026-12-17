# Agricultural Markets and Cold Storage

Locations of 3,327 mandis and 4,925 cold storage records from Bhuvan. Each layer includes names and source districts.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [mandis.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-markets-2026-12/mandis.gpkg.zip) | 3,327 | GeoPackage · ZIP | 198 KB |
| [mandis.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-markets-2026-12/mandis.parquet) | 3,327 | GeoParquet | 113 KB |
| [cold-storage.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-markets-2026-12/cold-storage.gpkg.zip) | 4,925 | GeoPackage · ZIP | 270 KB |
| [cold-storage.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-markets-2026-12/cold-storage.parquet) | 4,925 | GeoParquet | 160 KB |

## Reading the data

Use the mandi field for market names and name for cold stores. The source places several facilities at the same coordinates. A shared point can represent a town. The original Andhra Pradesh labels can include present-day Telangana.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

Checked 3,334 mandi rows and 5,001 cold storage rows. Removed eight repeated records and excluded unnamed or geographically inconsistent entries.

The country check uses the DataMeet SOI outline. For recognised state labels, the distance check excludes points more than 0.1 degree beyond the state boundary. It allows the historical Andhra Pradesh label in Telangana.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Bhuvan agriculture layers via Indian Open Maps](https://github.com/ramSeraph/indian_facilities/releases/tag/agriculture)
- [Bhuvan](https://bhuvan.nrsc.gov.in/)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-agricultural-markets/)
