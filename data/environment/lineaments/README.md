# Geological and Geomorphic Lineaments

The 1:250,000 map shows 34,937 lineaments in 11 classes, including fractures, faults, dykes and drainage alignments.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-lineaments/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-lineaments-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lineaments-2027-01/cleaned-lineaments-records.csv) | 35,330 | CSV | 2.0 MB |
| [cleaned-lineaments.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lineaments-2027-01/cleaned-lineaments.gpkg.zip) | 34,937 | GeoPackage · ZIP | 7.6 MB |
| [cleaned-lineaments.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lineaments-2027-01/cleaned-lineaments.parquet) | 34,937 | GeoParquet | 7.0 MB |
| [raw-lineaments.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lineaments-2027-01/raw-lineaments.parquet) | 35,330 | GeoParquet | 7.8 MB |

## Reading the data

One mapped line feature per distinct geometry with an unambiguous classification.

Join the index to the map on map_row. The kind field gives the original classification. Linework can extend beyond the India outline. A mapped fault gives no evidence of recent movement or site-specific seismic hazard.

## Checks

The source contains 35,330 rows. The map removes 362 repeated lines after checking both directions. It excludes 24 rows with conflicting classes and seven lines outside the outline. The index retains the source IDs and reasons.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/lineaments.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/lineaments.py source output
```

## Sources

- [NGDR Lineament at 250k](https://github.com/ramSeraph/indian_land_features/releases/tag/geomorphology)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
