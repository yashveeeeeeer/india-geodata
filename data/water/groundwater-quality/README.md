# Seasonal Groundwater Quality (Bhuvan)

549,883 pre-monsoon and 525,408 post-monsoon records. Includes pH, total dissolved solids, fluoride, arsenic, nitrate and other reported measurements.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [premonsoon.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-quality-2026-12/premonsoon.gpkg.zip) | 549,883 | GeoPackage · ZIP | 32.5 MB |
| [premonsoon.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-quality-2026-12/premonsoon.parquet) | 549,883 | GeoParquet | 15.2 MB |
| [postmonsoon.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-quality-2026-12/postmonsoon.gpkg.zip) | 525,408 | GeoPackage · ZIP | 31.1 MB |
| [postmonsoon.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-quality-2026-12/postmonsoon.parquet) | 525,408 | GeoParquet | 14.6 MB |

## Reading the data

Use sample_year for individual years and period for multi-year labels. Zero, truncated and future years have no assigned year. Alternate pH, fluoride and alkalinity fields were combined after testing for conflicts. Negative concentrations and pH outside (0, 14] are blank. Source zeros can include missing values. Units and detection limits vary or are undocumented. Retain the reporting agency when interpreting measurements. These historical observations cannot establish drinking water safety.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

The two layers contain 970,299 records with a single year. Each seasonal layer retains its own IDs and repeated samples. The country check excluded 193 points.

The country check uses the DataMeet SOI outline.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Bhuvan groundwater quality layers via Indian Open Maps](https://github.com/ramSeraph/indian_land_features/releases/tag/groundwater-prospects)
- [Ground Water Information System](https://bhuvan-app1.nrsc.gov.in/gwis/)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-groundwater-quality/)
