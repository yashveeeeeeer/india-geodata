# Landslide Footprints

Three inventories contain 193,936 distinct landslide footprints. The index links each shape to its Bhuvan, NDEM or NGDR records.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-landslide-footprints/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-landslide-footprints-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-landslide-footprints-2027-01/cleaned-landslide-footprints-index.csv) | 202,968 | CSV | 9.3 MB |
| [cleaned-landslide-footprints.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-landslide-footprints-2027-01/cleaned-landslide-footprints.gpkg.zip) | 193,936 | GeoPackage · ZIP | 62.0 MB |
| [cleaned-landslide-footprints.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-landslide-footprints-2027-01/cleaned-landslide-footprints.parquet) | 193,936 | GeoParquet | 66.2 MB |
| [raw-NGDR_Landslide_Polygons.parquet](https://github.com/ramSeraph/india_natural_disasters/releases/download/landslides/NGDR_Landslide_Polygons.parquet) | 61,049 | GeoParquet | 81.9 MB |
| [raw-NDEM_Landslides.parquet](https://github.com/ramSeraph/india_natural_disasters/releases/download/landslides/NDEM_Landslides.parquet) | 66,846 | GeoParquet | 14.9 MB |
| [raw-Bhuvan_Landslides.parquet](https://github.com/ramSeraph/india_natural_disasters/releases/download/landslides/Bhuvan_Landslides.parquet) | 75,073 | GeoParquet | 14.5 MB |

## Reading the data

One distinct polygon geometry per footprint. Several shapes can describe one landslide.

Join on footprint and use inventory with source_row to find the original record. Identical shapes count once after ring and part ordering. Overlaps remain, so adding areas would overstate the affected land.

## Checks

The source files contain 202,968 records. The index keeps 1,949 points and 23 polygons outside the outline off the map. The build repaired 58 invalid shapes and grouped 7,060 repeated footprints. Twenty shapes cross the outline and have blank areas. Other areas use EPSG:6933.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/landslide_footprints.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/landslide_footprints.py source output
```

## Sources

- [Landslides](https://github.com/ramSeraph/india_natural_disasters/releases/tag/landslides) · NRSC and the National Geoscience Data Repository via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

NRSC and the National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
