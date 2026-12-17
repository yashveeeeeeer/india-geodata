# Municipal Income and Expenditure

Income and expenditure in rupees for 2,736 urban local bodies across 20 states. The accounts include 1,539 municipalities with figures for both financial years.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-municipal-accounts.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-municipal-finance-2026-12/cleaned-municipal-accounts.csv) | 4,275 | CSV | 366 KB |
| [cleaned-municipalities.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-municipal-finance-2026-12/cleaned-municipalities.gpkg.zip) | 2,736 | GeoPackage · ZIP | 15.2 MB |
| [cleaned-municipalities.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-municipal-finance-2026-12/cleaned-municipalities.parquet) | 2,736 | GeoParquet | 18.6 MB |
| [raw-cityfinance.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-municipal-finance-2026-12/raw-cityfinance.parquet) | 3,368 | GeoParquet | 14.6 MB |

## Reading the data

The CSV contains one row per municipality and financial year. Join it to the map on cf_ulb_id. The map contains one polygon record per municipality with separate fields for each year. Missing years stay blank. Use the 1,539 shared identifiers to compare both years.

The raw file includes other years and source accounting fields. Cleaned totals require positive income and a reported, nonnegative expenditure. The district code comes from a point inside the municipal boundary.

## Checks

The source contains 3,368 features. We excluded repeated reporting identifiers and incomplete account pairs. We left a negative income figure for Pattukkottai in the raw file. Sanchore matched two district boundaries and was excluded. We repaired 26 municipal polygons. The cleaned table contains 2,597 records for 2021-22 and 1,678 for 2022-23.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/cityfinance.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/cityfinance.py source output
```

## Sources

- [CityFinance](https://www.cityfinance.in/home)
- [Municipal accounts and boundaries](https://bharatlas.com/view/cityfinance_ulbs)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

CityFinance accounts and Swachh Bharat Mission boundaries via bharatlas, GODL-India. District and country checks use LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://www.data.gov.in/government-open-data-license-india)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-municipal-finance/)
