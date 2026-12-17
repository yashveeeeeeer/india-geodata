# Drought by Micro-watershed

Weeks with mild, moderate or severe drought in 47,225 micro-watersheds. The table covers eight monsoons from 2017 to 2024. Coverage varies by year.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-drought-weeks.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-watershed-drought-2026-12/cleaned-drought-weeks.csv) | 377,800 | CSV | 27.3 MB |
| [cleaned-watershed-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-watershed-drought-2026-12/cleaned-watershed-index.csv) | 58,368 | CSV | 2.6 MB |
| [cleaned-watersheds.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-watershed-drought-2026-12/cleaned-watersheds.gpkg.zip) | 47,225 | GeoPackage · ZIP | 143.0 MB |
| [cleaned-watersheds.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-watershed-drought-2026-12/cleaned-watersheds.parquet) | 47,225 | GeoParquet | 137.1 MB |
| [raw-drought.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-watershed-drought-2026-12/raw-drought.parquet) | 58,368 | GeoParquet | 173.1 MB |

## Reading the data

Join the annual table to the map on uid. Each row covers one watershed and monsoon. In weekly_codes, 0 means no drought, 1 mild, 2 moderate and 3 severe. The four counts sum to weeks. Seasons vary in length. A missing or conflicting season has blank counts.

The table contains 336,628 usable observations. Coverage falls from 45,962 watersheds in 2022 to 29,296 in 2023 and 29,303 in 2024. Compare the same watersheds across years. The index retains each source tehsil. District codes locate a point inside each watershed. The area_ha field uses EPSG:6933.

## Checks

The source contains 58,368 rows with 49,613 identifiers. We compared polygon rings independently of their starting vertex and direction. We withheld 1,644 identifiers with conflicting footprints. We also screened for overlaps using interior points and a 12 m inset, excluding both shapes where the full overlap exceeded 1% of the smaller area. The index records exclusions for the country outline, district matches and watersheds with no usable year.

We counted drought classes from the weekly sequences. We restored 885 missing season lengths. The table marks 6,286 conflicting observations and 34,886 missing observations. A measured zero stays zero.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/drought.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/drought.py source output
```

## Sources

- [Drought by micro-watershed](https://bharatlas.com/view/core_mws_drought)
- [CoRE Stack](https://core-stack.org/)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

CoRE Stack drought data via bharatlas, CC BY 4.0. Changes include merging repeated watershed records, checking weekly classes and adding district references. Boundary checks use LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://creativecommons.org/licenses/by/4.0/)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-watershed-drought/)
