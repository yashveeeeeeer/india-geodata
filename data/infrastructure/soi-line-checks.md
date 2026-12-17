# Survey of India transport lines

Each row represents a mapped line feature. IDs refer to the original GeoParquet layer, using OBJECTID for ferries and objectid for the other layers. Distinct records can occupy the same position. A pair of identical endpoints alone does not establish a collapse if the line has intermediate vertices.

The four source files have 10,094 records. Seventeen have one component with all its vertices at a single point. The cleaned files withhold 14 records with no remaining line. The three other records retain their original nonzero components. The 10,080 output features are valid and have the same total geodesic line length as the inputs on the WGS 84 ellipsoid. This check covers line geometry, without establishing the alignment or operating status of a route.

| Layer | Object ID | Collapsed part, starting at 1 | Original parts | Parts kept |
| --- | ---: | ---: | ---: | ---: |
| SOI_Ferries | 458 | 2 | 2 | 1 |
| SOI_Ferries | 8277 | 1 | 1 | 0 |
| SOI_Ferries | 2415 | 1 | 1 | 0 |
| SOI_Ferries | 2529 | 1 | 1 | 0 |
| SOI_Ferries | 3480 | 1 | 1 | 0 |
| SOI_Ferries | 8102 | 1 | 1 | 0 |
| SOI_Ferries | 377 | 1 | 1 | 0 |
| SOI_Ferries | 4499 | 1 | 1 | 0 |
| SOI_Ferries | 5112 | 1 | 1 | 0 |
| SOI_Ferries | 8925 | 2 | 3 | 2 |
| SOI_Metros | 4 | 1 | 1 | 0 |
| SOI_Metros | 5 | 1 | 1 | 0 |
| SOI_Routes_over_glaciers | 190 | 1 | 1 | 0 |
| SOI_Routes_over_glaciers | 243 | 1 | 2 | 1 |
| SOI_Routes_over_glaciers | 42 | 1 | 1 | 0 |
| SOI_Steamer_service | 57 | 1 | 1 | 0 |
| SOI_Steamer_service | 51 | 1 | 1 | 0 |

## Rebuild

Place the four original .parquet files from [Inland waterways](inland-waterways/), [Railways](railways/) and [SOI roads](soi-roads/) in a directory named source. Use Python 3.12, PyArrow 26.0.1 and Shapely 2.2.0. From the repository root, run the following commands with a fresh output directory.

    python scripts/clean_soi_lines.py source checked
    python -m unittest discover -s tests -p test_soi_lines.py

The [builder](../../scripts/clean_soi_lines.py) checks the input SHA-256 values and affected IDs. The coordinates use the source GeoParquet default CRS, OGC:CRS84 with longitude first. The output updates bounding boxes and keeps the original layer attributes and feature order. The source files, attributions and licences listed on the three dataset pages still apply.

| Checked file | SHA-256 |
| --- | --- |
| cleaned-SOI_Ferries.parquet | `e57b4880a7a84e47b0d51328055be736cb42ea54a7a66ae9e445e1ed337dcde1` |
| cleaned-SOI_Metros.parquet | `a15407793b158e5bee7ef9fcd01e93a84d23510f70df3676ccadeb5c20c019e8` |
| cleaned-SOI_Routes_over_glaciers.parquet | `c8e003387724df93e9fd6cd35f5804fc410cc4a789725534a2158e30e9564769` |
| cleaned-SOI_Steamer_service.parquet | `effb90dd4cebab59c5c0ff4d352e9b2eb7e5072e56825fa8a6a6a8fbf8f926e7` |
