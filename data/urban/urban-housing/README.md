# Urban Housing (PMAY-U)

Houses sanctioned, grounded, completed and occupied in 752 district records. A separate PMAY-U table covers 5,113 urban areas. The maps cover 729 districts and 2,136 urban areas.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-pmay-cities.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-cities.csv) | 5,113 | CSV | 492 KB |
| [cleaned-pmay-cities.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-cities.gpkg.zip) | 2,136 | GeoPackage · ZIP | 10.9 MB |
| [cleaned-pmay-cities.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-cities.parquet) | 2,136 | GeoParquet | 13.2 MB |
| [cleaned-pmay-districts.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-districts.csv) | 752 | CSV | 46 KB |
| [cleaned-pmay-districts.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-districts.gpkg.zip) | 729 | GeoPackage · ZIP | 34.6 MB |
| [cleaned-pmay-districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/cleaned-pmay-districts.parquet) | 729 | GeoParquet | 40.9 MB |
| [raw-pmay-cities.pdf](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/raw-pmay-cities.pdf) | 5,113 | PDF | 450 KB |
| [raw-pmay-districts.pdf](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-urban-housing-2026-12/raw-pmay-districts.pdf) | 752 | PDF | 369 KB |

## Reading the data

The district report covers PMAY-U and PMAY-U 2.0. The city report covers PMAY-U and gives investment and central assistance in crore rupees. The two reports have different dates and coverage. Read them separately.

Use state and serial within each report. Join the district map on state_lgd and dist_lgd, and the city map on cf_ulb_id. The boundaries are reference areas. Blank counts correspond to dashes in the source. Grounded means construction started.

## Checks

The district rows sum to 12,768,032 sanctions. The ministry includes earlier JnNURM homes in some national totals. Eight districts report more homes in a later stage than in the preceding stage. We kept the published counts and marked them with stage_order_flag. Avoid calculating completion rates from those rows.

The district map uses 679 name matches and 50 reviewed spelling or name variants within the same state. We left out 19 rows affected by boundary changes and four with no corresponding district. The city map requires a unique name, state and municipal type in both tables, a unique CityFinance ID and an interior point in the stated state. The city CSV retains 2,977 unmatched records. We repaired seven mapped district boundaries and 20 mapped city boundaries.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [raw-cityfinance.parquet](https://data.bharatlas.com/economy/cityfinance-ulbs/CityFinance_ULBs.parquet) and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/housing.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio. The PDF tables use pdfplumber.

```sh
python scripts/release_layers/housing.py source output
```

## Sources

- [District and city reports](https://pmay-urban.gov.in/city-additional-details)
- [CityFinance municipal boundaries](https://bharatlas.com/view/cityfinance_ulbs)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Housing figures from the Ministry of Housing and Urban Affairs. CityFinance and Swachh Bharat Mission boundaries via bharatlas. Reference boundaries from LGD, Indian Open Maps, Survey of India and DataMeet. Each source retains its terms.

[Reuse terms](https://pmay-urban.gov.in/city-additional-details)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-urban-housing/)
