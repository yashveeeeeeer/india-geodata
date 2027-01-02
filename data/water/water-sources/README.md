# Rural Water Source Locations

The Jal Jeevan Mission file contains 596,037 water source entries. The map locates 326,317 of them in villages with matching codes and boundaries.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/water-sources/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-water-sources-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-water-sources-2027-01/cleaned-water-sources-index.csv) | 596,037 | CSV | 46.2 MB |
| [cleaned-water-sources.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-water-sources-2027-01/cleaned-water-sources.gpkg.zip) | 326,317 | GeoPackage · ZIP | 14.6 MB |
| [cleaned-water-sources.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-water-sources-2027-01/cleaned-water-sources.parquet) | 326,317 | GeoParquet | 7.4 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-water-sources-2027-01/raw-sources.csv) | 1 | CSV | 298 bytes |
| [raw-water-sources.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/jjm-facilities/JJM_facilities.parquet) | 1,431,977 | GeoParquet | 87.7 MB |

## Reading the data

One water source entry per index row. The map includes only distinct points inside the matched villages.

The raw facilities file also includes schools and childcare centres. The index keeps only water_source records. The source_row field counts from 1 in the full file. Join jjm_id and vil_lgd together to Village Household Tap Connections. A source outside a village can still serve it.

## Checks

All water coordinates agree with the original latitude and longitude fields. The map excludes 162,085 points outside the recorded village, 71,498 unconfirmed village matches, 26,741 records at shared points, 9,087 district conflicts and 309 other boundary failures. Each remains in the index without mapped coordinates.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [cleaned-village-taps.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-village-taps-2026-12/cleaned-village-taps.parquet), [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/water_sources.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/water_sources.py source output
```

## Sources

- [JJM Facilities](https://github.com/ramSeraph/indian_facilities/releases/tag/jjm-facilities)
- [Village polygons and codes](https://github.com/yashveeeeeeer/india-geodata/releases/tag/india-village-taps-2026-12)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Jal Jeevan Mission via Indian Open Maps. Credit to the DataMeet community. Village checks use the India Geodata village tap connection release. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
