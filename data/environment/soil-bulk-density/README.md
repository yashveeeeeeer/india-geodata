# India soil bulk density GIS

Modelled bulk density of the **fine earth fraction**, from ISRIC SoilGrids 2.0 at 250 m. This is one interpretation of soil density; it is not particle density, soil class, or a field measurement. The [FAO soil map](../soil/) contains classes, not density.

## Download the India GIS layer

[Choose a depth and download GeoTIFF](https://yashveeeeeeer.github.io/india-geodata/soil-bulk-density/) | [All release files](https://github.com/yashveeeeeeer/india-geodata/releases/tag/soil-bulk-density-india-2026-11-29)

Six India-wide Cloud Optimized GeoTIFFs, one per depth. Each has four bands in this order: **mean, median, q05, q95**. Open directly in QGIS, ArcGIS, R or Python. Base cells retain the original integer values and 250 m grid. Divide by 100 for g/cm3. Overviews use nearest-neighbour sampling.

The crop uses `data/administrative/country/india-soi.geojson`, the existing DataMeet SOI variant, including Lakshadweep and Andaman and Nicobar. The pixel-centre mask sets cells outside that outline to nodata. Source nodata inside the country is preserved, not filled. This outline is not a newly certified national boundary. Its hash and the original source URLs, hashes and retrieval headers accompany every depth.

Rebuild and verify from the original source tiles:

```bash
python -m pip install -r requirements-soil-bulk-density.txt
python scripts/build_soil_national.py --cache soil-source-cache --output soil-india --workers 6
python scripts/verify_soil_national.py --cache soil-source-cache --output soil-india --report soil-india/national-verification.json
```

The release includes the exact clipping outline pinned by the manifests; pass that file with `--boundary` to reproduce the same source snapshot. Completed source downloads are reused after hash checks. The verifier independently builds reference mosaics from the original VRT indexes and checks every output value, mask, grid, band order and quantile ordering. It also checks 50,000 cell centres with point-in-polygon tests and compares regional and island samples. Existing WCS benchmarks are retained. These checks establish faithful extraction; they do not establish field accuracy of the SoilGrids model.

## Choose a depth

Available intervals are **0-5, 5-15, 15-30, 30-60, 60-100 and 100-200 cm**. No depth is selected implicitly. Each interval has mean, median, q05 and q95. The latter two bound a 90% prediction interval; they are not temporal variation.

The example CSV has five demonstration coordinates at all six depths and four statistics, including masked land and ocean checks. It is not a nationwide survey. Per-depth CSVs contain the same rows split by interval. The six ZIPs contain small example GeoTIFFs around 77 E, 28 N, one file per statistic. These are projected bounding-box extracts, not administrative boundary clips.

- CSV: `bulk_density_g_cm3` is in **g/cm3**, numerically equal to kg/dm3.
- GeoTIFF and CSV `bdod_cg_cm3`: original integer **cg/cm3**. Divide by **100** once.
- Missing CSV values are blank with `status=nodata`. GeoTIFF nodata is **-32768**. Never treat it as a density or fill it with zero.
- Input `longitude,latitude` is WGS84, EPSG:4326. `cell_longitude,cell_latitude` identifies the sampled cell centre, not a new observation location.
- GeoTIFFs retain the native Interrupted Goode Homolosine WGS84 grid, 250 m cells. They are not EPSG:4326 rasters.

## Extract your coordinates

From a checkout of this repository:

```bash
python -m pip install -r requirements-soil-bulk-density.txt
python scripts/soil_bulk_density.py sample --points data/environment/soil-bulk-density/example-points.csv --depth all --output bulk-density.csv
```

Supply a CSV with columns `longitude,latitude` and optional `id`. To choose intervals, replace `--depth all` with, for example, `--depth 0-5cm 5-15cm`. All four statistics are included unless explicitly reduced with `--stat mean` or another selection. Keep uncertainty for interpretation.

The tool transforms coordinates in explicit longitude-first order and reads the containing native grid cell. It downloads only VRT indexes and the source tiles needed for your points. There is no interpolation, depth averaging, model training or invented value for a masked cell.

## Download a region, or plan an India download

```bash
python scripts/soil_bulk_density.py download --bbox 76.95 27.95 77.05 28.05 --depth all --output regional-soil
python scripts/soil_bulk_density.py download --bbox 68 6 98 38 --depth 0-5cm --output india-envelope --dry-run
```

Bounds are **west south east north**, in degrees. Remove `--dry-run` to download after checking the printed tile counts. The India envelope includes neighbours and ocean; no country polygon mask is applied. The projected envelope can extend beyond the input geographic rectangle. For a district or field study, use its smaller extent or a coordinate CSV.

For the checked 0-5 cm mean layer, this India envelope selects 490 source tiles, about 353 MB of uncompressed source pixels. Four statistics at all six depths are approximately 8.5 GB of source tiles, plus indexes and output storage. Counts can differ by layer. This avoids the roughly 120 GB global property download but still takes many sequential requests. Use a persistent cache to resume; completed original downloads are reused after checksum verification. Raster writing is blockwise. The regional command is optional; the complete country-clipped rasters are already available in the national release.

## Source, version and reproducibility

Source: [ISRIC SoilGrids 2.0 bulk density](https://maps.isric.org/generated/soilgrids/bdod.html), [original WebDAV tiles](https://files.isric.org/soilgrids/latest/data/bdod/). Checked on 2026-11-29. The checked VRT metadata identifies code `v2.0.0`, output `RUN03`, and a March 2020 input snapshot; this is not a 2026 measurement or annual series. Because `latest` is a rolling URL, each output manifest records exact source URLs, SHA-256 hashes, sizes, retrieval times and upstream Last-Modified/ETag headers. Cached source bytes are unchanged. Start with a new cache to check a newer upstream snapshot.

The regional rasters are losslessly compressed, aligned subsets of the original VRT, with unchanged integer values and masks. The CSVs add unit conversion and cell-centre coordinates. Source attribution: **ISRIC - World Soil Information, SoilGrids 2.0**. Data and these derivatives: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cite [Poggio et al. (2021)](https://doi.org/10.5194/soil-7-217-2021) and identify these extraction changes.

See ISRIC's [layer definitions, depths, units and uncertainty](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html) and [access and licence documentation](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_02.html). The REST API is documented as paused. WCS worked for valid-cell checks, but returned zero without a nodata tag for masked cells. Its generic DescribeCoverage unit string also does not describe bdod. This tool therefore reads original WebDAV values and masks, and uses the documented bdod units.

## Validation

`validation.json` records independent WCS comparisons with WebDAV extraction: all six depths and four statistics at the northern example, plus mean values at the other four coordinates for every depth. Masked responses remain missing in the delivered CSV. Run:

```bash
python -m unittest discover -s tests -p 'test_soil*.py'
python scripts/verify_soil_bulk_density.py --csv data/environment/soil-bulk-density/india-example-bulk-density.csv --output validation.json
```

Offline checks cover analytic reprojection, coordinate order, native-grid alignment, scaling and nodata. `integrity.json` records checksums and raster/CSV checks for the published downloads.
