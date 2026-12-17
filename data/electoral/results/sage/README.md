# Polling-station Votes & Locations -- SAGE

India’s 2019 Lok Sabha polling-station returns from SAGE Dataverse V5: 14,730,288 candidate-vote rows and 1,020,235 station records. Download all candidate votes as CSV, or choose GIS points for the 658,615 located stations (64.56%).

[Choose files and download](https://yashveeeeeeer.github.io/india-geodata/electoral/results/#electoral-results-sage) · [Release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/electoral-results-sage-2026-11-28) · [Metadata](metadata.json) · [File manifest](manifest.json) · [Checksums](SHA256SUMS)

## Coverage and geography

34 reported states/UTs; 1,020,235 stations, 658,615 located. 2019 Lok Sabha; Dataverse V5, files published 2026-11-04

Join the CSV to GIS points using `station_id`. For the original Parquet files, join candidate returns to station geometries using country, year, NAME1, NAME2, NAME3, NAME3_b and NAME3_c, matching null keys explicitly. Reproject source EPSG:3857 geometry before combining with WGS84 layers. Check geocoding method and missingness.

- 361,620 station records lack coordinates. Coverage is incomplete, including absent state/UT coverage; missing locations are not zero votes.
- Returns are candidate-by-station votes, not a constituency winners table.
- The geometry file stores WKB with EPSG:3857 metadata (early GeoParquet schema 0.1.0). The latitude/longitude columns in the returns use WGS84.
- Join files on country, year and all five NAME fields, preserving null keys. NAME3 alone is not a unique national identifier.
- Files are the licensed Dataverse V5 archive, not the later November 2026 website export; counts and columns can differ between editions.

## Files

| File | Format | Records | Size |
| --- | --- | ---: | ---: |
| [sage-india-candidate-votes-2019.csv.gz](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-sage-csv-2026-11-29/sage-india-candidate-votes-2019.csv.gz) | CSV (gzip) | 14730288 | 119.8 MB |
| [sage-india-returns-v5.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-sage-2026-11-28/sage-india-returns-v5.parquet) | parquet | 14730288 | 33.5 MB |
| [sage-india-geometries-v5.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-sage-2026-11-28/sage-india-geometries-v5.parquet) | geoparquet | 1020235 | 15.3 MB |

## Credit and reuse

Dasanaike, Noah, 2026, The Small-Area Global Elections (SAGE) Dataset, https://doi.org/10.7910/DVN/YGJR1L, Harvard Dataverse, V5. India files published 4 November 2026.

The Harvard Dataverse V5 deposit declares CC0 1.0. These two India files come from that deposit, not a newer website export. Please cite Noah Dasanaike and the dataset DOI. Source geometry is incomplete and is not an official constituency boundary.

See [sources](SOURCES.md) and [terms](TERMS.md). CSV checked 2026-11-29; original source checks remain dated 2026-11-28.

## CSV download

The compressed UTF-8 CSV contains every row and column from the published GIS package’s `candidate-votes.parquet`, including `station_id`. It retains all 1,020,235 stations, including those without coordinates. Extract the `.gz` file to get the CSV.

Join `station_id` to the existing `polling-stations.gpkg` or `polling-stations.parquet`. These IDs are specific to this SAGE V5 package. Rows describe candidate votes at polling stations, not constituency winners. Source vote values and flags are preserved.

Missing values use unquoted empty fields; empty strings remain quoted empty strings. Import NAME fields as text to preserve identifiers. Latitude and longitude use WGS 84 (EPSG:4326). The table has 14.7 million rows, so use a tool that supports large CSV files.

Every CSV cell was read back with the original column types and compared with the published Parquet table. See the [CSV audit](csv-audit.json). Rebuild with `python scripts/build-sage-csv.py --gis-archive path/to/sage-electoral-gis.zip --register` after preparing the package’s `candidate-votes.parquet` at the default input path, or supply `--input`.

## GIS download

[Download the GIS package](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-28/sage-electoral-gis.zip) (113.3 MB). 658,615 of 1,020,235 stations have locations. Vote-quality flags are included; leading candidates are not constituency winners.

See [GIS usage, processing and component credits](GIS.md) and the [audit](gis-audit.json).

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-results-sage/)
