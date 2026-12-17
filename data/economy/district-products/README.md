# One District One Product

1,243 district and product entries from the December 2025 list. The map links 1,220 entries to 751 districts and gives each district’s primary product and sector.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-district-products.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-district-products-2026-12/cleaned-district-products.csv) | 1,243 | CSV | 91 KB |
| [cleaned-district-products.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-district-products-2026-12/cleaned-district-products.gpkg.zip) | 751 | GeoPackage · ZIP | 36.0 MB |
| [cleaned-district-products.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-district-products-2026-12/cleaned-district-products.parquet) | 751 | GeoParquet | 42.5 MB |
| [raw-odop-v33.pdf](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-district-products-2026-12/raw-odop-v33.pdf) | 1,243 | PDF | 831 KB |

## Reading the data

Each CSV row is a programme designation with its original serial number, category and sector. Join the table to the map on state_lgd and dist_lgd. The map has one feature per matched district. Use the CSV to count products by sector. The list gives no production volumes or sales.

The source reports 773 districts and lists four more where a product was pending. We kept the 31 December 2025 edition separate from later announcements.

## Checks

The CSV reproduces all 773 primary, 320 secondary, 103 tertiary and 47 other entries. Rows 59 to 61 use Nandyal and Nandyala for the same district. Both spellings link to LGD 755. We left 20 entries affected by changes in district boundaries and two without a polygon in the table only. Row 286, Raigarh - Bilaigarh, is ambiguous. We kept it separate from row 290, Sarangarh-Bilaigarh. The map includes eight repaired district geometries.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/products.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio. The PDF tables use pdfplumber.

```sh
python scripts/release_layers/products.py source output
```

## Sources

- [Product list, version 33](https://static.investindia.gov.in/s3fs-public/2026-02/odop_product_list.pdf)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

Products and sectors from DPIIT and Invest India. District boundaries from the Local Government Directory via Indian Open Maps. Original source terms apply.

[Reuse terms](https://static.investindia.gov.in/s3fs-public/2026-02/odop_product_list.pdf)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-district-products/)
