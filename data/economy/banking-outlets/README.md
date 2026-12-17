# Bank Branches and Service Points (RBI)

162,056 branches, 58 extension counters and 216,858 service point records. The service layer distinguishes ATMs, cash recyclers, deposit machines and kiosks.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [bank-branches.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-banking-outlets-2026-12/bank-branches.gpkg.zip) | 162,114 | GeoPackage · ZIP | 10.3 MB |
| [bank-branches.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-banking-outlets-2026-12/bank-branches.parquet) | 162,114 | GeoParquet | 5.2 MB |
| [bank-service-points.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-banking-outlets-2026-12/bank-service-points.gpkg.zip) | 216,858 | GeoPackage · ZIP | 11.3 MB |
| [bank-service-points.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-banking-outlets-2026-12/bank-service-points.parquet) | 216,858 | GeoParquet | 5.0 MB |

## Reading the data

The branch layer includes extension counters. Use type and subtype to separate outlet classes. Several machines can share one address. IFSC values are retained only when they match the eleven-character format. This snapshot cannot confirm current opening status or payment details.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

Checked 379,500 source records. The India outline excluded 385 points. A further 143 were more than 0.1 degree from their reported state.

The country check uses the DataMeet SOI outline. For recognised state labels, the distance check excludes points more than 0.1 degree beyond the state boundary.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [RBI banking outlets via Indian Open Maps](https://github.com/ramSeraph/indian_facilities/releases/tag/banking)
- [Banking Outlet Locator](https://data.rbi.org.in/DBIE/#/banking-outlet)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-banking-outlets/)
