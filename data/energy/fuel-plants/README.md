# Ethanol Plants and Oil Refineries

Locations of 304 ethanol plants and 22 oil refinery sites in the VEDAS energy directory.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-fuel-plants/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-ethanol-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-ethanol-index.csv) | 320 | CSV | 34 KB |
| [cleaned-ethanol.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-ethanol.gpkg.zip) | 304 | GeoPackage · ZIP | 26 KB |
| [cleaned-ethanol.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-ethanol.parquet) | 304 | GeoParquet | 27 KB |
| [cleaned-refineries-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-refineries-index.csv) | 23 | CSV | 3 KB |
| [cleaned-refineries.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-refineries.gpkg.zip) | 22 | GeoPackage · ZIP | 6 KB |
| [cleaned-refineries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/cleaned-refineries.parquet) | 22 | GeoParquet | 14 KB |
| [raw-ethanol.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/raw-ethanol.parquet) | 320 | GeoParquet | 27 KB |
| [raw-refineries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fuel-plants-2027-01/raw-refineries.parquet) | 23 | GeoParquet | 4 KB |

## Reading the data

One named location per map point. One source entry per index row.

Within each list, source_row starts at 1. A repeated location points to the first matching entry in location_row. The district and state describe the mapped position. The refinery index keeps the original district label. Capacity fields lack verified units and are omitted.

## Checks

Six ethanol entries repeat a name and position. Six others share three points under different names, three disagree with their states and one falls outside the outline. The index keeps all 320 entries. Two of the 23 refinery entries describe the same company and point at Motikhavdi. The map shows that location once.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/fuel_plants.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/fuel_plants.py source output
```

## Sources

- [Ethanol Plants and Oil Refineries source files](https://github.com/ramSeraph/indian_power_infra/releases/tag/power-sources)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

VEDAS, Space Applications Centre, ISRO via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
