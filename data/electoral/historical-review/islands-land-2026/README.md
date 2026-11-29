# Islands -- 2026 OSM land (2 PCs)

Two current mapped coastline footprints carry the whole-UT identities in the 2004 ECI roster. The source snapshot was last modified on **28 November 2026 at 01:54:16 UTC**. This is a fixed research geography, not an exact 2004 shoreline or a certified boundary. Source imagery and mapping dates vary.

[Download boundaries and matching nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/pc-island-land-2026-11). Select **Islands -- 2026 OSM land (2 PCs)** on the [boundary page](https://yashveeeeeeer.github.io/india-geodata/electoral/#historical-pc-islands-land-2026) or [nightlights page](https://yashveeeeeeer.github.io/india-geodata/nightlights/).

| Seat | Source polygons | Area, sq km |
| --- | ---: | ---: |
| Andaman & Nicobar Islands, U01 PC 1 | 292 | 7,410.214893 |
| Lakshadweep, U06 PC 1 | 32 | 30.928560 |

The build dissolves existing OSM land polygons without redrawing their coordinates. It excludes the complete Little Coco Island polygon, which belongs to Myanmar. Originals are unchanged. Geometry is valid, with no material overlaps; the exported GeoJSON and GeoParquet agree.

All 13 inhabited Lakshadweep place points and all 52 inhabited Andaman/Nicobar place points available in the NCSCM directory pass the 100 m placement screen. This limited directory is not an exhaustive island inventory. Overall GeoDOI comparison IoU is 0.9519 and 0.9799 respectively; the sources may share imagery. Nine official Lakshadweep high-tide outlines show varying shoreline agreement, with IoU 0.6973-0.9705. Kiltan's partial official lines have median boundary separation 12.25 m and 95th percentile 69.46 m. These are consistency measures, not survey accuracy.

**Minor islets, rocks and tidal features are incompletely mapped.** [Known differences](known-differences.csv) records the unresolved features and official links. The source convention is mean high-water springs, but undated imagery cannot establish the tidal status of each omitted bar. Coastline polygons do not represent maritime jurisdiction or remove inland water. The later footprint cannot recover pre-tsunami Andaman shorelines.

The same footprint is used for every nightlights year. Native DMSP covers 1992-2013, with 34 satellite-year observations per seat. Native VIIRS covers 2012-2025; 2012 is April-December. Harmonized Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025 remain separate columns. VIIRS 2026 covers January-October, with monthly files and an observation-weighted partial-year composite. All **230 annual and 22 monthly/composite** independent polygon-raster checks passed. Existing verified raster crops were reused and previous panels were not rebuilt. Pixel-centre extraction at the native sensor resolution cannot resolve every small islet.

[Provenance](provenance.json) pins source files, snapshot time, methods and reference links. [Geometry checks](geometry-verification.json) and [raster verification](verification.json) record the separate checks. Boundaries and OSM source subsets are **ODbL 1.0**, copyright OpenStreetMap contributors; see [LICENSE.txt](LICENSE.txt). Small NCSCM vector reference subsets retain attribution to the public ramSeraph coastal archive; they do not contribute to the output geometry. GeoDOI comparison polygons and official map images are not redistributed.

Code: [boundary build](../../../../scripts/build-islands-land-pc.py), [separate geometry checks](../../../../scripts/verify-islands-land-pc.py) and [raster packaging](../../../../scripts/package-reviewed-pc-nightlights.py). Download the GeoDOI comparison files from the [earlier source register](../existing-source-followup-2026-11/source-receipts.json) for local verification; their source-specific terms apply.

```sh
python scripts/build-islands-land-pc.py --evidence data/electoral/historical-review/islands-land-2026 --existing-registry EXISTING_GEOMETRY/editions.json --output BUILD
python scripts/verify-islands-land-pc.py --build BUILD --geodoi-root GEODOI_COMPARISON_DIRECTORY
python scripts/build-historical-nightlights.py --geometry BUILD/geometry --cache CACHE --original-build ORIGINAL_BUILD --verified-build VERIFIED_BUILD --output BUILD
python scripts/build-viirs-partial-year.py --geometry BUILD/monthly-geometry --monthly VERIFIED_MONTHLY --output BUILD/monthly-panels
python scripts/package-reviewed-pc-nightlights.py --build BUILD --output RELEASE --release-url RELEASE_URL --evidence data/electoral/historical-review/islands-land-2026 --stem india-pc-islands-land-2026 --builder build-islands-land-pc.py --verifier verify-islands-land-pc.py
```

The output includes GeoJSON, GeoParquet, polygon lineage and matching tables. These two current-land alternatives are recorded separately in the [coverage ledger](current-coverage.csv); historical coastline and minor-island gaps remain open.
