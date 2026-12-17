# Irrigation Wells by District

Dug wells and shallow, medium and deep tube wells in the Sixth Minor Irrigation Census. The table covers 21,931,924 groundwater schemes. The map covers 592 districts.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-irrigation-wells.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-irrigation-wells-2026-12/cleaned-irrigation-wells.csv) | 783 | CSV | 114 KB |
| [cleaned-irrigation-wells.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-irrigation-wells-2026-12/cleaned-irrigation-wells.gpkg.zip) | 592 | GeoPackage · ZIP | 30.7 MB |
| [cleaned-irrigation-wells.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-irrigation-wells-2026-12/cleaned-irrigation-wells.parquet) | 592 | GeoParquet | 36.5 MB |
| [raw-irrigation-wells.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-irrigation-wells-2026-12/raw-irrigation-wells.parquet) | 785 | GeoParquet | 23.1 MB |

## Reading the data

Use the CSV for national totals. The map contains 570 district counts and 22 reported zeros. It covers 19,483,794 schemes. Another 2,448,130 schemes belong to 41 former districts. Their counts stay in the table under counts_pre_split. A new district has no separate count in this edition.

Join on state_lgd and dist_lgd. Blank figures denote missing or inapplicable counts. The four well types sum to total. The field in_use_pct_known divides wells in use by those with known operating status. It stays blank when the denominator is zero.

## Checks

The table retains 783 district codes. We excluded two source rows with code zero and no observations. Of the 150 blank totals, 57 are new districts, 76 have no wells listed and 17 were outside census coverage. The type totals match the ministry report for all four categories.

Ten districts have 33 wells with details unknown, including 15 in Thane. Counting these separately reconciles the status and depth totals. We used checked LGD polygons with the same district keys and verified the source shapes.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/wells.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/wells.py source output
```

## Sources

- [Sixth Minor Irrigation Census, groundwater schemes](https://bharatlas.com/view/mi6_wells_districts)
- [National totals by type](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2041539&lang=2&reg=48)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

Sixth Minor Irrigation Census, Minor Irrigation (Statistics) Wing, Ministry of Jal Shakti, via data.gov.in and bharatlas. GODL-India. District boundaries from LGD via Indian Open Maps.

[Reuse terms](https://www.data.gov.in/government-open-data-license-india)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-irrigation-wells/)
