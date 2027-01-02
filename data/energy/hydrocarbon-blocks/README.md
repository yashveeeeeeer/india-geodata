# Hydrocarbon Blocks and Fields

Six series from the Directorate General of Hydrocarbons cover 810 block and field records on land and offshore. The map retains the basin and series for each record.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-hydrocarbon-blocks/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-hydrocarbon-blocks-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-hydrocarbon-blocks-2027-01/cleaned-hydrocarbon-blocks-index.csv) | 810 | CSV | 58 KB |
| [cleaned-hydrocarbon-blocks.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-hydrocarbon-blocks-2027-01/cleaned-hydrocarbon-blocks.gpkg.zip) | 810 | GeoPackage · ZIP | 309 KB |
| [cleaned-hydrocarbon-blocks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-hydrocarbon-blocks-2027-01/cleaned-hydrocarbon-blocks.parquet) | 810 | GeoParquet | 286 KB |
| [raw-hydrocarbon-blocks.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/NGDR_Hydrocarbon_Blocks.parquet) | 810 | GeoParquet | 299 KB |

## Reading the data

One polygon record per source id. Each record may contain several parts.

Use id across the six series. A block name can recur. Offshore features are retained. The source does not establish current operating rights or production.

## Checks

Three invalid geometries were repaired. Each repair changed projected area by less than 1%. All 810 geometries are distinct. The series overlap and cannot be added to measure total acreage.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/hydrocarbon_blocks.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/hydrocarbon_blocks.py source output
```

## Sources

- [Mining](https://github.com/ramSeraph/indian_land_features/releases/tag/mining) · Directorate General of Hydrocarbons via NGDR via Indian Open Maps

Directorate General of Hydrocarbons via NGDR via Indian Open Maps. Credit to the DataMeet community. Original source terms apply.
