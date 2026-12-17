# Colleges by AISHE Code

25,443 colleges in the 2020 NCOG directory. The map covers 19,959 colleges whose coordinates match their reported state and district.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-college-directory.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-colleges-2026-12/cleaned-college-directory.csv) | 25,443 | CSV | 5.1 MB |
| [cleaned-colleges.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-colleges-2026-12/cleaned-colleges.gpkg.zip) | 19,959 | GeoPackage · ZIP | 1.5 MB |
| [cleaned-colleges.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-colleges-2026-12/cleaned-colleges.parquet) | 19,959 | GeoParquet | 991 KB |
| [raw-colleges.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-colleges-2026-12/raw-colleges.parquet) | 25,443 | GeoParquet | 3.3 MB |

## Reading the data

Use aishe_code to join the directory and map. The directory gives the institution name, affiliation, management, year established and district. The map covers 669 districts. The source is a survey extract with its own coverage.

The shared_point field marks a location reported for several institutions in the source. The mapped records occupy 18,174 distinct locations. Count colleges by AISHE code.

## Checks

Every AISHE code is unique. We converted single-member MultiPoints to points and checked each against the source longitude and latitude. The map excludes 5,355 district mismatches, 106 state mismatches, 13 points without a unique district and 10 outside the reference outline. The directory retains each record with its map_status.

The establishment year for C-63570 was recorded as 1. We left the year blank and set year_withheld. We converted the source text NULL to a blank in the directory fields. The survey year remains 2020.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/colleges.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/colleges.py source output
```

## Sources

- [NCOG college locations](https://github.com/ramSeraph/indian_facilities/releases/tag/education)
- [AISHE survey reports](https://aishe.gov.in/document-category/aishe-final-reports/)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

NCOG college records via Indian Open Maps. Boundary checks use LGD, Indian Open Maps, Survey of India and DataMeet. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/education-colleges/)
