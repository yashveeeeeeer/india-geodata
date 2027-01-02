# Aggregate Flood Inundation, 1998 to 2022

The NDEM map shows 122,292 inundation polygons from a combined 25-year footprint. It has no individual flood dates, frequencies or depths.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-flood-extent/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-flood-extent-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-flood-extent-2027-01/cleaned-flood-extent-records.csv) | 122,388 | CSV | 4.4 MB |
| [cleaned-flood-extent.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-flood-extent-2027-01/cleaned-flood-extent.gpkg.zip) | 122,292 | GeoPackage · ZIP | 30.4 MB |
| [cleaned-flood-extent.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-flood-extent-2027-01/cleaned-flood-extent.parquet) | 122,292 | GeoParquet | 28.6 MB |
| [raw-flood-extent.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-flood-extent-2027-01/raw-flood-extent.parquet) | 122,388 | GeoParquet | 27.0 MB |

## Reading the data

One inundation polygon record in the combined footprint. A single record can have several parts.

Join polygon_id to the record index. The area_m2 field uses EPSG:6933 and covers only polygons entirely inside the reference outline. The absence of a mapped footprint does not rule out flooding. The source gives no confirmed working scale.

## Checks

All 122,388 source geometries are valid and distinct. The map excludes 96 polygons outside the reference outline. Another 411 touch or cross it and retain their original shapes with blank areas. The index records the boundary check for every source row.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/flood_extent.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/flood_extent.py source output
```

## Sources

- [NDEM All India aggregate flood inundation 1998 to 2022](https://github.com/ramSeraph/india_natural_disasters/releases/tag/floods)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

NDEM, National Remote Sensing Centre, via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
