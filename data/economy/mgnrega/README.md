# MGNREGA Employment by District

Households employed, days worked, wages and spending under MGNREGA in 739 districts. March 2026 figures are available for 719 districts.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-mgnrega-2025-26.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mgnrega-2026-12/cleaned-mgnrega-2025-26.csv) | 739 | CSV | 109 KB |
| [cleaned-mgnrega-2025-26.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mgnrega-2026-12/cleaned-mgnrega-2025-26.gpkg.zip) | 739 | GeoPackage · ZIP | 37.0 MB |
| [cleaned-mgnrega-2025-26.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mgnrega-2026-12/cleaned-mgnrega-2025-26.parquet) | 739 | GeoParquet | 44.1 MB |
| [raw-mgnrega-2025-26.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mgnrega-2026-12/raw-mgnrega-2025-26.parquet) | 785 | GeoParquet | 23.1 MB |

## Reading the data

Each district appears once. The report_month field gives the last reported month of the financial year. Filter to 2026-03 for year-end comparisons. Spending is in lakh rupees and mean daily wages are in rupees.

The pct_100_days field gives the share of households that worked under the scheme and completed 100 days. Five March reports record no participating households, leaving 714 districts with a March percentage. The state and district codes used by MGNREGA are separate from the LGD codes.

## Checks

The source contains 785 shapes. We excluded 46 without reports and retained 20 earlier reports with their dates. Each report matches one LGD district. Eight retained district polygons needed repair. The March records contain 57,106,203 participating households, of which 2,271,538 completed 100 days.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/mgnrega.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/mgnrega.py source output
```

## Sources

- [MGNREGA district statistics](https://data.gov.in/resource/district-wise-mgnrega-data-glance)
- [District extract](https://bharatlas.com/view/mgnrega_districts)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

Ministry of Rural Development figures via bharatlas, GODL-India. District boundaries from LGD via Indian Open Maps.

[Reuse terms](https://www.data.gov.in/government-open-data-license-india)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-mgnrega/)
