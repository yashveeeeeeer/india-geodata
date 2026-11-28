# Polling-station Votes & Locations -- SAGE -- GIS download

GeoPackage and GeoParquet points, plus all candidate votes linked by station_id. Coordinates use WGS 84 (EPSG:4326).

658,615 of 1,020,235 stations have locations. Vote-quality flags are included; leading candidates are not constituency winners.

## Use the data

Open polling-stations.gpkg in QGIS or another GIS. Join candidate-votes.parquet using station_id for individual candidates. The GeoParquet points contain the same location and leading-candidate attributes. unlocated-stations.csv retains stations without accepted coordinates.

Leading candidates exclude NOTA and are blank for ties, missing or negative votes, and zero-vote contests. vote_total_matches flags discrepancies between summed votes and the source total. These flags describe the source, without correcting its vote values. Points are source geocodes, not official polling-station surveys.

## Credits and reuse

Dasanaike, Noah, 2026, The Small-Area Global Elections (SAGE) Dataset, https://doi.org/10.7910/DVN/YGJR1L, Harvard Dataverse, V5. India files published 4 November 2026.

The Harvard Dataverse V5 deposit declares CC0 1.0. These two India files come from that deposit, not a newer website export. Please cite Noah Dasanaike and the dataset DOI. Source geometry is incomplete and is not an official constituency boundary.



Result attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.

## Processing and validation

All six source key fields (NAME1, NAME2, NAME3, NAME3_b, NAME3_c and year) match exactly, with nulls treated consistently. Every candidate row has a station_id. Source EPSG:3857 points are transformed to EPSG:4326 and checked against the source latitude and longitude. Missing locations are not inferred. Original downloads are unchanged.

See audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/GIS.md.
