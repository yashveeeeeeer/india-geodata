# Boundary editions and partial-year VIIRS

The [download selector](https://yashveeeeeeer.github.io/india-geodata/nightlights/) offers five products for 20 electoral editions and Census 2011 districts: original DMSP, annual VIIRS, harmonized Li and Chen, monthly VIIRS 2026, and a separate partial-year VIIRS composite. CSV and Parquet contain the same values. The original annual files and their URLs are preserved.

## Boundary versions

Select the source edition, not a data year, to choose geometry. Older maps stay fixed when applied to later rasters; a 2026 data row does not imply a 2026 boundary. The [edition index](https://yashveeeeeeer.github.io/india-geodata/nightlights/boundary-editions.json) records source URLs, exact input paths and hashes, seat counts, licenses and exclusions. Two historical ECI archives have unresolved coordinate systems and no estimates.

The preparation script repairs polygonal copies and unions repeated rows belonging to one seat. It rejects conflicting names for a repeated seat key. Sangha, display areas and nonpositive seat codes have blank statistics. Census district code 0 remains explicitly labelled as an unassigned area. Pre-2008 state identifiers use `ST_CODE` because some source state names conflict with their codes. Source overlaps between different seats remain; constituency sums are not additive national totals.

The index's `table_boundary_edition` field identifies the edition value inside each file. Existing panel identifiers are preserved.

## January–October 2026

As checked on 28 November 2026, EOG's latest monthly release is October. January–September use the official [Earth Engine VCMSLCFG collection](https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_MONTHLY_V1_VCMSLCFG); October uses [EOG's original files](https://eogdata.mines.edu/nighttime_light/monthly_notile/v10/2026/202610/vcmslcfg/). Both provide average radiance and cloud-free observation counts. The files record exact periods and source hashes.

For pixel p, the partial-year value is `sum(radiance[p,m] * observations[p,m]) / sum(observations[p,m])` over available months with positive observation counts. Invalid and missing pixels are excluded; observed negative radiance is retained. The resulting pixel values are aggregated to each polygon by pixel-centre membership. This is not an average of constituency monthly means. Outputs include observed-month coverage, complete-month pixel counts and observation totals.

This is a derived partial-year composite, not EOG's annual product. [Monthly V1](https://eogdata.mines.edu/products/vnl/) retains background and temporary lights that annual V2 processes differently. Missing observations and seasonal coverage can affect comparisons. Do not append these values to the annual or harmonized series as though processing and periods were identical. Li ends in 2024, Chen in 2025 and original DMSP V4 in 2013.

## Code and checks

Use Python 3.12 and `requirements-constituency-data.txt`. Retain the verified annual source cache and original build described in the [main instructions](README.md#reproduce). Place boundary inputs at the paths recorded in the edition index. Commands run from the repository root:

```sh
python scripts/prepare-nightlights-editions.py --local-gis INDIA_GIS --electoral-cache inputs/electoral --original-build .cache/boundary-nightlights --output .cache/extended/geometry
python scripts/verify-historical-pc-nightlights.py --geometry .cache/extended/geometry --parliamentary-source inputs/electoral/release/india-pc-pre2008-reconstructed.parquet --output .cache/extended/historical-pc-geometry-check.json
python scripts/build-nightlights-editions.py --geometry .cache/extended/geometry --cache .cache/ntl --original-build .cache/boundary-nightlights --output .cache/extended
python scripts/build-viirs-partial-year.py --geometry .cache/extended/geometry --monthly .cache/extended/monthly --output .cache/extended/monthly-panels
python scripts/package-nightlights-editions.py --build .cache/extended --original-release .cache/nightlights-release --output .cache/extended-release --release-url RELEASE_DOWNLOAD_URL
```

Prepare monthly inputs using `scripts/export-viirs-monthly-2026.js` in the Earth Engine Code Editor, then `scripts/fetch-viirs-monthly.py` and `scripts/prepare-eog-monthly.py`. The Python scripts expose their arguments with `--help`; the downloader uses Windows `curl.exe`. Authorized EOG downloads and an authorized Earth Engine project are required. Temporary export URLs stay outside Git.

Checks cover tile CRCs, bitwise pixel copies, source and geometry hashes, independent Shapely membership, a separate temporal reduction, complete edition/year/month coverage and CSV/Parquet round trips. These verify the computation; they do not establish the legal accuracy of a boundary or validate a harmonization model. Raster and boundary source terms remain applicable, including non-commercial and share-alike restrictions where stated. The 2026 result-map mirrors have no declared reuse license; their geometry is not redistributed in this extension.
