# Coal Blocks and Coalfield Basins

Boundaries of 1,060 coal blocks and 62 coalfield basinal areas. The block file includes exploration categories.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-coalfields/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-coal-basins-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-basins-records.csv) | 62 | CSV | 4 KB |
| [cleaned-coal-basins.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-basins.gpkg.zip) | 62 | GeoPackage · ZIP | 859 KB |
| [cleaned-coal-basins.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-basins.parquet) | 62 | GeoParquet | 1022 KB |
| [cleaned-coal-blocks-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-blocks-records.csv) | 1,060 | CSV | 92 KB |
| [cleaned-coal-blocks.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-blocks.gpkg.zip) | 1,060 | GeoPackage · ZIP | 2.4 MB |
| [cleaned-coal-blocks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/cleaned-coal-blocks.parquet) | 1,060 | GeoParquet | 2.9 MB |
| [raw-coal-basins.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/raw-coal-basins.parquet) | 62 | GeoParquet | 1010 KB |
| [raw-coal-blocks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coalfields-2027-01/raw-coal-blocks.parquet) | 1,060 | GeoParquet | 2.6 MB |

## Reading the data

One exploration block or basinal area per source polygon record.

The area_m2 field gives each feature’s area in square metres using EPSG:6933. The overlap field marks features sharing more than one square metre with another feature in the same layer. Dissolve overlaps before measuring combined coverage. The files cannot establish current mining rights or coal production.

## Checks

Repairs to 15 block geometries and five basin geometries changed each area by less than 0.0001%. The checks found 281 overlapping pairs of blocks and five pairs of basins above one square metre. The shapes retain those overlaps.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/coalfields.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/coalfields.py source output
```

## Sources

- [Coal Blocks and Coalfield Basins source files](https://github.com/ramSeraph/indian_land_features/releases/tag/mining)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
