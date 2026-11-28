# Nightlights on the additional historical PC editions

Two existing reconstructed boundary files are added: 174 PCs in Bihar, Madhya Pradesh and Uttar Pradesh before the 2000 reorganisations, and 174 PCs in those successor states plus Jharkhand and Chhattisgarh afterward. The geometry is approximate research geometry from corrected AC polygons. See the [boundary review](../../electoral/historical-review/README.md) and [statutory composition and provenance](../../electoral/results/HISTORICAL_REORGANISATION.md).

Every output keeps one boundary edition fixed across satellite years. `boundary_first_election_year` and `boundary_last_election_year` describe election applicability, not the satellite period. The transition year 2000 is excluded from automatic election joins. Native DMSP, annual VIIRS and the Li/Chen harmonizations retain the existing source years, units, masks and methods described in [EXTENDED.md](EXTENDED.md). Monthly VIIRS covers January-October 2026; the partial-year composite weights each pixel by cloud-free observations and remains separate from annual VIIRS.

The 348 boundary records were independently compared with unions of their recorded AC members. All symmetric differences were zero. There are 189 distinct geometries; the other 159 records reuse identical geometry statistics. The additional build passed 805 independent region-year checks, 77 monthly/composite checks and 4,096 sampled temporal calculations. CSV/Parquet round trips, missing-value handling, expected years, satellite identities, source coverage and unique keys were checked. All 210 earlier download records are retained unchanged.

The code reuses the completed crop cache rather than extracting global rasters again. It verifies each crop's checksum, source manifest, original receipt, grid and calculation code before use. New computations use the same pixel-centre membership and independent point-in-polygon checks as the earlier release. The reuse mapping is included in the release so each output seat can be traced to its calculated geometry.

```bash
python scripts/prepare-historical-nightlights.py \
  --boundaries BOUNDARY_RELEASE --evidence data/electoral/results \
  --assembly CORRECTED_AC/AC_All_Final.shp \
  --existing-geometry VERIFIED_BUILD/geometry --output BUILD/geometry

python scripts/build-historical-nightlights.py \
  --verified-build VERIFIED_BUILD --geometry BUILD/geometry \
  --cache RASTER_CACHE --original-build ORIGINAL_ANNUAL_BUILD --output BUILD

# Copy geometry/historical-unique.parquet and geometry/monthly-editions.json
# into BUILD/monthly-geometry, naming the JSON editions.json.
python scripts/build-viirs-partial-year.py \
  --geometry BUILD/monthly-geometry --monthly VERIFIED_BUILD/monthly \
  --output BUILD/monthly-panels

python scripts/package-historical-nightlights.py \
  --build BUILD --baseline-downloads BASELINE_DOWNLOADS.json \
  --output RELEASE --release-url RELEASE_DOWNLOAD_URL
```

`BASELINE_DOWNLOADS.json` is the unchanged [210-file index](https://github.com/yashveeeeeeer/india-geodata/releases/download/nightlights-editions-2026-11/downloads.json). `BOUNDARY_RELEASE` contains the two existing reorganisation GeoParquets and their audit. The scripts verify the reviewed composition and input hashes before calculating. [Download the additional data and verification records](https://github.com/yashveeeeeeer/india-geodata/releases/tag/nightlights-historical-2026-11), or use the [version selector](https://yashveeeeeeer.github.io/india-geodata/nightlights/).
