# Remaining historical PCs: checked additions and exclusions

Later source checks and three additional coarse research footprints are recorded in the [latest review](../source-verification-2026-11-29/README.md). This page preserves the earlier 526-seat snapshot.

Checked 29 November 2026 against the 2004 roster. The public research collection covers **526 of 543 historical identities**, plus two separately labelled current-land alternatives. This is identity coverage, not a boundary-accuracy percentage. Original archives and existing download URLs are preserved.

| Group from the remaining 18 | Result |
|---|---|
| Hardwar | Published 2004-reference research extent and matching panels: [release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-hardwar-2026-11). Existing SHRUG district reused; official membership, unchanged district jurisdiction and independent map placement checked. |
| Andaman & Nicobar; Lakshadweep | Published [2026 mapped-land alternatives and panels](https://github.com/yashveeeeeeer/india-geodata/releases/tag/pc-island-land-2026-11). Historical shorelines and some minor islands remain unresolved. These two do not close historical gaps. |
| Almora; Nainital | Local research boundaries and all panel versions built and checked. Six district shells retained; only the historical Champawat split interpreted. Held-out map RMSE 1.269 km; no pair overlap or source-district loss. Census-map reproduction terms remain unresolved, so no public boundary link is enabled. |
| Pondicherry | Local later-map proxy and all panel versions built and checked. All four regions, 22 components and 59 official institution points checked. The 2001 account's 17 sq km Yanam plus disputed 13 sq km is not resolved as 2004 geography. Source-map terms remain separate and unresolved. |
| Tehri Garhwal; Garhwal | Exact lineage for all 168 transferred villages recovered and matched to existing polygons. Forest territory, the older Dehradun municipality/cantonment, and Deoprayag/Bah Bazar still require checked geometry. Whole modern Jakholi is not a valid shortcut. |
| Delhi, all seven | Original coordinates are broadly geographic, but central partitions fail independent locality checks. Red Fort is assigned to New Delhi rather than Chandni Chowk; Paharganj controls miss their required PC by about 0.9-1.0 km. Translation/scale corrections to ACs do not resolve all membership. The 13 split ACs need appropriate historical unit geometry. |
| Baramulla; Jammu; Ladakh | PMGSY unions leave forest/territory gaps and conflict with retained PCs. A Jammu candidate overlaps retained Udhampur by 231.43 sq km. Claimed/display territory does not establish administered electoral coverage. No replacement or new panel published. |

The two published additions passed 345 annual and 33 monthly/partial polygon-raster checks in total. All 61 release assets were anonymously downloaded and matched local hashes. Both version selectors and all 20 new panel download records were checked on the live website. There are 290 public nightlights download records; earlier records are unchanged.

The three locally checked research polygons passed another 345 annual and 33 monthly/partial checks, plus CSV/Parquet numerical roundtrips and GeoJSON serialization checks. They remain local files, not public releases or certified boundaries. Their geometry uncertainty is distinct from raster aggregation correctness. `verification-summary.json` records the results without copying source maps or restricted inputs.

Each panel keeps native DMSP (1992-2013, retaining satellite overlaps), native VIIRS (2012-2025), Li DMSP-like (1992-2024) and Chen VIIRS-like (1992-2025) separate. The two harmonized scales occupy separate columns. VIIRS 2012 is April-December; 2026 is January-October and explicitly partial-year. All years use a fixed selected geometry.

## Reproduce local panels

The local evidence bundles contain geometry builders, inputs, controls and source-specific terms. The repository provides `scripts/prepare-research-nightlights.py`, `scripts/build-historical-nightlights.py`, `scripts/build-viirs-partial-year.py` and `scripts/package-local-research-nightlights.py`. The preparer accepts an input file, its hash and edition metadata. Existing verified raster crops and observation masks are reused. The local packager requires a matching geometry-review receipt and checks every new polygon against every source raster; it creates no public URLs.

Source permissions and geography are separate checks. [Census policy](https://censusindia.gov.in/census.website/en/node/286) requests permission for reproduction. SHRUG's CC BY-NC-SA licence does not automatically license an additional map trace. DataMeet's unsimplified source uses CC BY-SA 2.5 India; official Puducherry map components have their own terms. No original PDF or map image is republished here.
