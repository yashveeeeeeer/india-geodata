# Lithology of India, 1:50,000

Rock types, geological ages, formations and sheet references for 358,812 mapped units from the National Geoscience Data Repository.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-lithology/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-lithology-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lithology-2027-01/cleaned-lithology-index.csv) | 360,622 | CSV | 25.6 MB |
| [cleaned-lithology.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lithology-2027-01/cleaned-lithology.gpkg.zip) | 358,812 | GeoPackage · ZIP | 680.1 MB |
| [cleaned-lithology.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-lithology-2027-01/cleaned-lithology.parquet) | 358,812 | GeoParquet | 767.7 MB |
| [raw-lithology.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/geology/NGDR_Lithology_50k.parquet) | 3,966,842 | GeoParquet | 587.0 MB |

## Reading the data

One retained rock unit per polygon record. The same footprint can appear under several source identifiers.

Join on gid. The index links to the first occurrence of each record in the source. The 1:50,000 map describes surface geology. Adjacent and overlapping sheets are not a seamless survey.

## Checks

The source repeats 360,622 records across eleven styles. The index excludes 365 repeated footprints, 336 records with conflicting labels, one without a rock type, 265 with unresolved geometry and 843 outside the outline. Another 4,271 cross the outline and retain their source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/lithology.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/lithology.py source output
```

## Sources

- [Geology](https://github.com/ramSeraph/indian_land_features/releases/tag/geology) · National Geoscience Data Repository via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
