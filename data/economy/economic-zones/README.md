# Special Economic Zone Locations

The directory lists 376 Special Economic Zone records by name, sector and location. The map contains 350 points.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-economic-zones/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-economic-zones-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-economic-zones-2027-01/cleaned-economic-zones-index.csv) | 376 | CSV | 83 KB |
| [cleaned-economic-zones.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-economic-zones-2027-01/cleaned-economic-zones.gpkg.zip) | 350 | GeoPackage · ZIP | 39 KB |
| [cleaned-economic-zones.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-economic-zones-2027-01/cleaned-economic-zones.parquet) | 350 | GeoParquet | 38 KB |
| [raw-economic-zones.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-economic-zones-2027-01/raw-economic-zones.parquet) | 376 | GeoParquet | 71 KB |

## Reading the data

One zone record per serial in the source directory.

The map locates directory entries. It does not show legal boundaries or operating status. The shared_point field marks coordinates used by more than one source record. The index keeps the source state, name and serial even where map fields are blank.

## Checks

For 24 records, the latitude or longitude differs from the mapped point by more than one millionth of a degree. Two further points disagree with their source states. All 26 stay in the index without coordinates. Records sharing a point have distinct names, locations or sectors.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/economic_zones.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/economic_zones.py source output
```

## Sources

- [GatiShakti SEZ Parks](https://github.com/ramSeraph/indian_industries/releases/tag/general)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Ministry of Commerce and Industry through PM GatiShakti via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
