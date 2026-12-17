# Nightlights on fixed district, AC and PC boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/nightlights/)

Panel data are aggregated from source raster pixels inside fixed boundary editions. The download page offers original DMSP, original VIIRS, two harmonized series, and January–October 2026 monthly and partial-year VIIRS. No district-to-AC allocation is used for these panels.

The [edition and 2026 extension](EXTENDED.md) covers 20 electoral editions plus Census 2011 districts. It documents the monthly calculation, source differences and reproducible commands. The original annual files below remain unchanged.

The [historical PC additions](HISTORICAL.md) reuse existing reorganisation boundaries and separately reviewed research versions. The version selector lists current coverage; earlier download URLs are preserved.

The [remaining-14 review](../../electoral/historical-review/final-14-review/) adds separate source-footprint, cartographic and island-reference editions, plus Almora/Nainital statistics without a hosted boundary. [Tehri Garhwal and Garhwal](../../electoral/historical-review/western-approximation/) are available as a separate approximated edition with matching nightlights. These additions do not establish exact historical boundaries.

## Products

| Product | Source and period | Interpretation |
| --- | --- | --- |
| Original DMSP | EOG V4 stable lights, 1992–2013 | Native 0–63 digital numbers. The 34 satellite-year composites remain separate. These values are not calibrated radiance. |
| Original VIIRS | EOG VNL V2.1, 2012–2021; V2.2, 2022–2025 | Masked average radiance, nW/cm²/sr. The 2012 file covers April–December. |
| Li DMSP-like | Figshare 9828827, version 10, 1992–2024 | Intercalibrated DMSP through 2013; converted VIIRS from 2014. `sum_gt7` follows the source's low-light threshold. |
| Chen VIIRS-like | Scientific Version 2; Harvard Dataverse dataset version 10.1, 1992–2025 | Modelled from DMSP through 2012; VIIRS-derived annual data from 2013, with the source product's processing and grid. |

Li and Chen occupy separate columns in the harmonized table. They do not form a single combined scale. Li's 2025 fields are blank because that source ends in 2024. The papers' original coverage differs from these updated releases: Li (2020) describes 1992–2018, Chen (2021) describes Version 1 for 2000–2018, and Chen (2026) describes Version 2 through 2024. The pinned datasets supply the later years.

The EOG pre-dawn DMSP extension is a separate product with different observation times. It must not be interpreted as an unchanged continuation of the V4 evening series.

## Geography and calculation

| Level | Fixed edition | Source features |
| --- | --- | --- |
| District | DataMeet Census 2011 | 640 district codes plus unassigned code 0 |
| AC | Susewind 2014 reference, GeoParquet conversion | 4,076 rows; Sangha excluded from spatial calculations |
| PC | DataMeet 2019, full geometry | 543 |

The editions remain fixed across all years. AC coverage is incomplete. Source file names identify reference editions, not a claim that all geometry reflects one delimitation order. See the [boundary audit](../../electoral/README.md).

Invalid polygons are repaired in prepared copies; original source files are preserved. Each polygon is evaluated separately using pixel-centre membership on the unchanged raster grid. Overlapping source polygons can therefore include the same pixel. Do not treat summed constituency values as a disjoint national total. No resampling, fractional-edge weighting or crosswalk weights are applied.

Annual calculations exclude raster nodata, non-finite and negative values; DMSP values above 63, including its 255 no-observation flag, are excluded. Valid zero-valued background pixels remain in the mean. An empty or excluded region has blank statistics and zero valid pixels. Native VIIRS additionally requires finite, positive cloud-free observation counts (`cf_cvg > 0`). Pixels without observations are excluded, with their counts recorded in `pixels_without_observations`. The separate monthly extension retains observed negative radiance.

Means are arithmetic means of source pixel values. Sums add those values, without weighting by pixel area, and are not radiant flux. The Li and original DMSP grids are about 30 arc seconds; native VIIRS is 15 arc seconds. The downloaded Chen files use approximately 0.0044915764-degree cells, about 16.17 arc seconds, despite the paper's nominal 15-arc-second description. The audit records each file's actual transform. Raw sums across these grids are not directly comparable.

## Files and checks

CSV and Parquet use `region_id` as the stable geography key. Combine it with `year`; original DMSP also needs `satellite`. `source_id` is only unique within the relevant source state or edition. Boundary edition, source filename, source status, period, geometry repair, valid-pixel count and grid-pixel count accompany the statistics. Harmonized source fields have `dmsp_like_` or `viirs_like_` prefixes.

`sources.json` pins every input filename, version, URL, size and checksum. Annual audits record raster transforms, source and code hashes, and comparisons with Shapely point-in-polygon calculations independent of the Rasterio masks. Packaging checks keys, missingness, means against sums, CSV/Parquet round trips and the earlier district panel. Native VIIRS pixels are compared bitwise across the study rectangle against EOG's original archive for 2012 and its official Earth Engine collections for 2013–2025. Their coverage bands determine the observation mask. Packaging requires both the source comparison and the masked rebuild. These checks verify computation and source identity; they do not validate model accuracy or the legal accuracy of boundaries.

The earlier district panel assigned each raster cell to a single district. Where the source polygons overlap, this removed cells from Alwar. The new implementation evaluates every polygon independently. In the 2004 check, Alwar recovers six Li-grid cells and 26 Chen-grid cells. Li sums in all other districts are unchanged; Chen differences elsewhere are within the previous two-decimal rounding. `harmonized-district-changes.json` records the comparison. Overlapping polygon totals are not additive national totals.

The 2012–2013 change in Chen crosses from modelled to VIIRS-derived data. Assess results sensitive to the baseline again on the observed period. DMSP saturation, source calibration, masking and differing grids can affect trends even after harmonization.

## Reproduce

Use Python 3.12. Download the [Susewind AC GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral/constituencies/Susewind_Assembly_Constituencies_2014.parquet) into `inputs/`. District and PC shapefiles are already in the repository. Source rasters stay outside Git in `.cache/ntl/`.

```sh
python -m pip install -r requirements-constituency-data.txt
python scripts/fetch-nightlights-sources.py --series dmsp_like viirs_like viirs
python scripts/build-boundary-nightlights.py --ac inputs/Susewind_Assembly_Constituencies_2014.parquet --manifest data/remote-sensing/nightlights-boundaries/sources.json --series dmsp_like viirs_like dmsp
python scripts/build-boundary-nightlights.py --ac inputs/Susewind_Assembly_Constituencies_2014.parquet --manifest data/remote-sensing/nightlights-boundaries/sources.json --series viirs --output initial-viirs-build
python -m unittest discover -s tests -p test_constituency_data.py
```

Before building, download the original DMSP V4 files from EOG into the cache folders listed in `sources.json`. EOG downloads require an account. The VIIRS input is a Cloud-Optimized GeoTIFF mirror. Save the original 2012 EOG radiance and `cf_cvg` archives in `inputs/eog/`; their URLs and checksums are in `sources.json` and `viirs-2012-coverage.json`. For 2013–2025, run `scripts/export-viirs-verification.js` in the Earth Engine Code Editor and save its temporary tile manifest as `inputs/viirs-verification-tiles.geojson`. Temporary download URLs stay outside Git.

Keep the initial native VIIRS build in a separate directory, then apply coverage to the release build:

```sh
python scripts/verify-eog-viirs.py --originals inputs/eog --coverage-manifest data/remote-sensing/nightlights-boundaries/viirs-2012-coverage.json --geometry .cache/boundary-nightlights/geometry --years 2012 --output eog-2012-report.json
python scripts/verify-earthengine-viirs.py --downloads inputs/viirs-verification-tiles.geojson --output earthengine-report.json
python scripts/mask-boundary-viirs.py --base-build initial-viirs-build --reports eog-2012-report.json earthengine-report.json --originals inputs/eog
python scripts/package-boundary-nightlights.py --products harmonized viirs dmsp --viirs-verification eog-2012-report.json earthengine-report.json
```

The packager refuses missing source comparisons, incomplete year coverage or aggregates without the verified observation mask. A partial build is not a complete release. Earth Engine access uses an authorized Cloud project; EOG's programmatic access has separate subscription terms.

## Sources and terms

- [EOG DMSP](https://eogdata.mines.edu/products/dmsp/) and [VIIRS](https://eogdata.mines.edu/products/vnl/): CC BY 4.0. VIIRS mirror: [Baobab Tech](https://data-geo.baobabtech.app/vnl). These products were made using nighttime-light data produced by the Earth Observation Group, Payne Institute for Public Policy, Colorado School of Mines.
- [Li et al. (2020), Scientific Data](https://doi.org/10.1038/s41597-020-0510-y); [Figshare version 10](https://doi.org/10.6084/m9.figshare.9828827.v10): CC BY 4.0.
- [Chen et al. (2021), Earth System Science Data](https://doi.org/10.5194/essd-13-889-2021); [Chen et al. (2026), Journal of Remote Sensing](https://doi.org/10.34133/remotesensing.0874); [Version 2 dataset](https://doi.org/10.7910/DVN/YGIVCD): CC0 as recorded in dataset version 10.1.
- [DataMeet districts](https://github.com/datameet/maps/tree/master/Districts): CC BY 2.5 India. [DataMeet full PC geometry](../../electoral/parliamentary-constituencies/national/README.md): CC BY-SA 2.5 India.
- [Susewind AC reference geometry](https://doi.org/10.4119/unibi/2674065): CC BY-NC-SA 4.0. AC outputs retain these attribution, non-commercial and share-alike terms; the repository's general license does not replace source-specific terms.
