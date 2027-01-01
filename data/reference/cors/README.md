# Survey of India GNSS Reference Stations

Locations of 1,030 satellite positioning reference stations. The directory lists 1,035 station IDs.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/reference-cors/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-cors-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cors-2027-01/cleaned-cors-index.csv) | 1,035 | CSV | 104 KB |
| [cleaned-cors.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cors-2027-01/cleaned-cors.gpkg.zip) | 1,030 | GeoPackage · ZIP | 71 KB |
| [cleaned-cors.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cors-2027-01/cleaned-cors.parquet) | 1,030 | GeoParquet | 50 KB |
| [raw-cors.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/misc/SOI_CORS_locations.parquet) | 1,035 | GeoParquet | 79 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cors-2027-01/raw-sources.csv) | 1 | CSV | 277 bytes |

## Reading the data

One continuously operating reference station (CORS) per station ID.

The map uses the state and district containing the station. The index keeps the directory label in source_state. Coordinates describe station locations and have no survey epoch or height. Use Survey of India for positioning services and operational status.

## Checks

The district and state boundaries place Kavaratti in Lakshadweep, Puducherry in Puducherry and Ranikor in Meghalaya. The directory lists Kerala, Tamil Nadu and Arunachal Pradesh respectively. Four other stations lack a unique district match and one falls outside the reference outline. All five remain in the index without coordinates.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/cors.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/cors.py source output
```

## Sources

- [Survey Of India Continuously Operating Reference Stations](https://github.com/ramSeraph/indian_facilities/releases/tag/misc)
- [CORS station map](https://corswebmap.surveyofindia.gov.in/)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Survey of India via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
