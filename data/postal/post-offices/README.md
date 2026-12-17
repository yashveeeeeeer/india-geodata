# Post Office Locations (Bhuvan)

146,370 post office records with delivery status and PIN codes where available. Office names and codes are checked against an October 2025 directory.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [post-offices.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-post-offices-2026-12/post-offices.gpkg.zip) | 146,370 | GeoPackage · ZIP | 8.7 MB |
| [post-offices.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-post-offices-2026-12/post-offices.parquet) | 146,370 | GeoParquet | 4.5 MB |

## Reading the data

The points come from Bhuvan. PostalGIS and the directory provide checks only. The pin_in_directory flag tests the six-digit code. The directory_match and postalgis_match flags test both PIN and office name after removing punctuation, spaces and common office suffixes. A missing match can reflect a spelling change or closure. Unusable PINs are blank in 6,881 rows. Use the directory for current routing.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries.

## Checks

Compared 152,118 Bhuvan entries with 110,917 PostalGIS records and the directory. Matched 82,569 retained name and PIN pairs to the directory. Excluded contacts, photographs and unrecognised office type labels.

The country check uses the DataMeet SOI outline. Records with the same published values and coordinates appear once.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Bhuvan and PostalGIS via Indian Open Maps](https://github.com/ramSeraph/indian_facilities/releases/tag/post-offices)
- [All India PIN code directory](https://www.data.gov.in/catalog/all-india-pincode-directory-through-webservice)
- [Directory snapshot, 3 October 2025](https://github.com/devzoy/indian-pincode/tree/de51d22420f79573e61875e734403aa526fbcac4/data)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/postal-post-offices/)
