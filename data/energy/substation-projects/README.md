# REC Substation Projects

The REC directory lists 8,879 substation project records across five scheme labels. The map shows 8,260 distinct positions.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-substation-projects/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-substation-projects-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-substation-projects-2027-01/cleaned-substation-projects-index.csv) | 8,879 | CSV | 1.0 MB |
| [cleaned-substation-projects.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-substation-projects-2027-01/cleaned-substation-projects.gpkg.zip) | 8,260 | GeoPackage · ZIP | 515 KB |
| [cleaned-substation-projects.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-substation-projects-2027-01/cleaned-substation-projects.parquet) | 8,260 | GeoParquet | 290 KB |
| [raw-substation-projects.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-substation-projects-2027-01/raw-substation-projects.parquet) | 8,879 | GeoParquet | 870 KB |

## Reading the data

One record per scheme and record ID. A project entry need not represent a new substation.

Use project_type for the original NEW, AUG and EXISTING labels. The field record_updated combines two source date columns. The map omits capacity and feeder length fields. The directory cannot establish current operating status.

## Checks

The map excludes 458 records at shared coordinates and 136 state conflicts. Another 23 records lack a reliable boundary match. One is unnamed and one has inconsistent coordinates. The index preserves each source row and the reason for any exclusion.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/substation_projects.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/substation_projects.py source output
```

## Sources

- [REC Power Sub Stations](https://github.com/ramSeraph/indian_power_infra/releases/tag/power-stations)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

REC Limited through BharatMaps via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
