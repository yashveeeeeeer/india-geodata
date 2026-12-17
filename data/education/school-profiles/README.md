# School Enrolment and Teachers

Locations, management, enrolment and teacher counts for 943,888 schools in 603 districts. The school year is unverified.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-school-districts.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-profiles-2026-12/cleaned-school-districts.csv) | 783 | CSV | 40 KB |
| [cleaned-schools.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-profiles-2026-12/cleaned-schools.gpkg.zip) | 943,888 | GeoPackage · ZIP | 57.8 MB |
| [cleaned-schools.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-profiles-2026-12/cleaned-schools.parquet) | 943,888 | GeoParquet | 26.4 MB |
| [raw-udise.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-profiles-2026-12/raw-udise.parquet) | 2,940,912 | GeoParquet | 99.1 MB |

## Reading the data

School codes are 11 characters. Keep leading zeros when joining tables. The shared_point flag marks distinct school codes at the same location. The source date field is empty, so the academic year remains unknown.

District ratios divide total enrolment by total teachers for schools reporting positive values for both. The in_ratio flag identifies those 931,449 schools. The district CSV reports ratios for 602 districts with at least 25 qualifying schools. Counts describe the matched sample.

## Checks

Every source identifier occurs twice in the 2,940,912 raw rows. Each pair agreed on all fields except the export ID. Of 1,470,456 distinct records, 460,826 lacked a school code and 129 had a code outside the 11-digit format. Of the 1,009,501 remaining records, 943,888 were inside India and matched exactly one district with the declared LGD codes. Schools with distinct codes at a shared point remain separate.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/schools.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/schools.py source output
```

## Sources

- [NCOG school extract](https://github.com/ramSeraph/indian_facilities/releases/tag/education)
- [UDISE+](https://udiseplus.gov.in/)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

The raw files retain the original source terms. Credit DataMeet, Indian Open Maps and the original government agencies for the source layers.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/education-school-profiles/)
