# Delhi Land Use Plan Archive

The archived Delhi Development Authority map contains 10 land use classes. The checked layer includes 4,638 polygons.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-delhi-land-use/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-delhi-land-use-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-delhi-land-use-2027-01/cleaned-delhi-land-use-records.csv) | 4,722 | CSV | 336 KB |
| [cleaned-delhi-land-use.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-delhi-land-use-2027-01/cleaned-delhi-land-use.gpkg.zip) | 4,638 | GeoPackage · ZIP | 2.6 MB |
| [cleaned-delhi-land-use.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-delhi-land-use-2027-01/cleaned-delhi-land-use.parquet) | 4,638 | GeoParquet | 2.7 MB |
| [raw-delhi-land-use.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-delhi-land-use-2027-01/raw-delhi-land-use.parquet) | 4,722 | GeoParquet | 2.1 MB |

## Reading the data

One land use feature per plan_id. The index includes all 4,722 source features.

The land_use field comes from luse2041 in the MPD41_LANDUSE layer. Join plan_id to the original fid. Areas in square metres use EPSG:6933. The index keeps the source issue and the reason for any exclusion. The archive cannot establish which proposals took effect.

## Checks

Eight self-intersections were repaired. Each area changed by less than 0.0001%. The map excludes 66 features flagged by the source, 16 with an interior point outside the Delhi reference boundary and two with conflicting uses over the same 226 square metres.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/delhi_land_use.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/delhi_land_use.py source output
```

## Sources

- [DDA Delhi Land Use Plan](https://github.com/ramSeraph/indian_land_features/releases/tag/urban-land-use)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Delhi Development Authority via Indian Open Maps. Credit to the DataMeet community. Boundary checks use Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
