# Polling Station Locations, April 2017

The map includes 497,794 polling station locations checked against the April 2017 archive. The index lists all 905,217 records in the spatial file.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-polling-2017/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-polling-2017-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-polling-2017-2027-01/cleaned-polling-2017-index.csv) | 905,217 | CSV | 75.4 MB |
| [cleaned-polling-2017.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-polling-2017-2027-01/cleaned-polling-2017.gpkg.zip) | 497,794 | GeoPackage · ZIP | 22.8 MB |
| [cleaned-polling-2017.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-polling-2017-2027-01/cleaned-polling-2017.parquet) | 497,794 | GeoParquet | 8.2 MB |
| [raw-polling-2017.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/elections/ECI_PollingStations_2017.parquet) | 905,217 | GeoParquet | 35.8 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-polling-2017-2027-01/raw-sources.csv) | 1 | CSV | 301 bytes |

## Reading the data

One station per mapped point. The index keeps every row of the spatial extract.

The station key combines state_code, assembly_code and station_number. Preserve codes as text. The district comes from the point and can differ from the 2017 label. The map excludes shared positions, including all Daman and Diu entries. Several stations can occupy the same building.

## Checks

The original CSV contains 905,315 rows, 98 more than the spatial file. For 53,181 Bihar entries the CSV reverses latitude and longitude. The check accepts the reversed pair only if it matches the spatial file and passes the state check. The index marks ambiguous codes, nonnumeric station numbers, shared locations and geographic conflicts.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [stations-2017.zip](https://raw.githubusercontent.com/aaronrudkin/IndianPollingStations/master/out.zip), [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/polling_2017.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/polling_2017.py source output
```

## Sources

- [ECI Polling Stations 2017](https://github.com/ramSeraph/indian_facilities/releases/tag/elections)
- [April 2017 polling station archive](https://github.com/aaronrudkin/IndianPollingStations)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Election Commission of India. April 2017 archive by Aaron Rudkin. Spatial extract via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
