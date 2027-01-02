# Earthquake Focal Mechanisms, 1977 to 2019

Strike, dip and rake for 127 earthquake mechanisms with reported coordinates inside the India outline. The map uses the location recorded for each mechanism.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-focal-mechanisms/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-focal-mechanisms-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-focal-mechanisms-2027-01/cleaned-focal-mechanisms-index.csv) | 2,497 | CSV | 38 KB |
| [cleaned-focal-mechanisms.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-focal-mechanisms-2027-01/cleaned-focal-mechanisms.gpkg.zip) | 127 | GeoPackage · ZIP | 12 KB |
| [cleaned-focal-mechanisms.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-focal-mechanisms-2027-01/cleaned-focal-mechanisms.parquet) | 127 | GeoParquet | 19 KB |
| [raw-focal-mechanisms.parquet](https://github.com/ramSeraph/india_natural_disasters/releases/download/earthquakes/NGDR_Earthquake_CMT_Beachballs.parquet) | 4,994 | GeoParquet | 6.1 MB |

## Reading the data

One reported mechanism per origin time in this extract.

Use source_row and other_row to locate the two polarity symbols in the original file. Angles are in degrees and depth is in kilometres. The time standard and magnitude scale are unspecified.

## Checks

The 4,994 polygons are parts of 2,497 symbols. Each pair agrees on time, coordinates and mechanism parameters. The index flags the 127 locations inside the outline. Locations describe the reported mechanism and may differ from the epicentre. The data do not measure rupture area.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/focal_mechanisms.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/focal_mechanisms.py source output
```

## Sources

- [Earthquakes](https://github.com/ramSeraph/india_natural_disasters/releases/tag/earthquakes) · National Geoscience Data Repository via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
