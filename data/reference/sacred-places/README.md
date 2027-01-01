# Sacred Groves, Water Bodies and Other Sites

Locations of 956 sacred places in six Bhuvan categories, including groves, water bodies, caves and mountains.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/reference-sacred-places/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-sacred-places-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-sacred-places-2027-01/cleaned-sacred-places-index.csv) | 1,008 | CSV | 141 KB |
| [cleaned-sacred-places.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-sacred-places-2027-01/cleaned-sacred-places.gpkg.zip) | 956 | GeoPackage · ZIP | 69 KB |
| [cleaned-sacred-places.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-sacred-places-2027-01/cleaned-sacred-places.parquet) | 956 | GeoParquet | 52 KB |
| [raw-sacred-places.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-sacred-places-2027-01/raw-sacred-places.parquet) | 1,008 | GeoParquet | 103 KB |

## Reading the data

One source location per map point. The index includes all 1,008 entries.

Use record_id within this edition or source_row for the original row number, starting at 1. A point can represent a larger landscape. The directory gives no site boundaries, access rights or protection status.

## Checks

Source coordinate columns agree with all 1,008 geometries. The map omits 25 entries with shared coordinates, 21 whose state labels differ from the geographic state, four outside the outline and two with uncertain districts. The index retains these entries without mapped coordinates.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/sacred_places.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/sacred_places.py source output
```

## Sources

- [Bhuvan ENVIS Sacred Places](https://github.com/ramSeraph/indian_facilities/releases/tag/cultural)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Environmental Information System through Bhuvan via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
