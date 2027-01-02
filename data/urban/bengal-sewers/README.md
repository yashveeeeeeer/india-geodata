# West Bengal Sewer Lines and Manholes

The maps contain 14,009 sewer lines across 15 local bodies and 6,119 manholes and related facilities across 10 local bodies.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-bengal-sewers/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-sewer-lines-records.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-lines-records.csv) | 14,199 | CSV | 887 KB |
| [cleaned-sewer-lines.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-lines.gpkg.zip) | 14,009 | GeoPackage · ZIP | 2.6 MB |
| [cleaned-sewer-lines.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-lines.parquet) | 14,009 | GeoParquet | 2.4 MB |
| [cleaned-sewer-points-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-points-index.csv) | 6,178 | CSV | 663 KB |
| [cleaned-sewer-points.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-points.gpkg.zip) | 6,119 | GeoPackage · ZIP | 266 KB |
| [cleaned-sewer-points.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/cleaned-sewer-points.parquet) | 6,119 | GeoParquet | 146 KB |
| [raw-sewer-lines.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/raw-sewer-lines.parquet) | 14,199 | GeoParquet | 2.7 MB |
| [raw-sewer-points.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sewers-2027-01/raw-sewer-points.parquet) | 6,178 | GeoParquet | 301 KB |

## Reading the data

One sewer feature per map record. Each index keeps every source row in its layer.

Keep ulb_code as text and join each map to its own index using source_row. The two files cover different towns. They contain no verified flow directions. Depth, diameter and capacity fields lack confirmed units and are omitted.

## Checks

The maps exclude 100 repeated line records and 52 repeated point records. Another 58 lines and seven points share geometry with different IDs. The index also flags 32 lines with self-intersections or other non-simple geometry. The source marks 545 sewer line localities as NA. These fields are blank in the cleaned files.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/bengal_sewers.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/bengal_sewers.py source output
```

## Sources

- [West Bengal Sewer Lines and Manholes source files](https://github.com/ramSeraph/indian_facilities/releases/tag/urban-sanitation)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

West Bengal AMRUT via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
