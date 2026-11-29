# Reproduce the Delhi panels

Download the two-seat GeoParquet from the [Delhi research release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-delhi-2026-11). `delhi-build-input.json` pins that file and its scope. Re-preparing this released file reproduces the original prepared-geometry SHA256 exactly: `7064c9ec8bd085b92429396bd1ab90bcb9712d3000adc8165a2ea3b9a2d16d23`.

The existing [boundary nightlights workflow](../../../remote-sensing/nightlights-boundaries/README.md) supplies the original raster downloads, manifests, extraction and observation masks. Reuse its verified cache; do not resample a different raster or substitute current constituency boundaries.

From the repository root, with the checked source cache at `CACHE` and the downloaded geometry at `INPUT.parquet`:

```sh
python scripts/prepare-research-nightlights.py --input INPUT.parquet --metadata data/electoral/historical-review/source-verification-2026-11-29/delhi-build-input.json --registry CACHE/nightlights-extended/geometry-latest/editions.json --output BUILD
python scripts/build-historical-nightlights.py --geometry BUILD/geometry --cache CACHE/ntl --original-build CACHE/boundary-nightlights --verified-build CACHE/nightlights-extended --output BUILD
python scripts/build-viirs-partial-year.py --geometry BUILD/monthly-geometry --monthly CACHE/nightlights-extended/monthly --output BUILD/monthly-panels
python scripts/verify-delhi-research-nightlights.py --repository . --build BUILD --cache CACHE --original ORIGINAL_DELHI.parquet --output independent-verification.json
```

`ORIGINAL_DELHI.parquet` is the unmodified seven-seat `U05_PC.shp` attribute/geometry table from the existing ECI archive, read with GeoPandas and saved as Parquet. Its original missing CRS metadata is retained. The verifier compares the two accepted seats' original WKB and recalculates every raster record using separate windows and pixel-centre tests. It imports no production aggregation functions.

The checked outputs contain 68 DMSP satellite-year rows, 28 native VIIRS rows, 68 harmonized rows, 20 monthly rows and two partial-year rows. Li and Chen values remain separate columns. VIIRS 2012 covers April-December; 2026 covers January-October only. Every source year uses the same two research footprints.

`scripts/package-public-research-nightlights.py` checks the pinned geometry review, explicit research scope, source hashes, all independent raster checks and serialization roundtrips before creating a package. Its command help documents the review record. It never uploads files. Numerical verification does not resolve the documented datum, fine-split or boundary-placement limits.
