# Remaining 14 historical parliamentary identities

Reviewed on 29 November 2026 against the 2004 roster and each applicable delimitation framework. Ten identities now have separate downloadable research footprints; two have checked statistics only. Tehri Garhwal and Garhwal remain incomplete. None of these additions establishes an exact or certified historical boundary.

| Identities from the remaining set | Available files | Limits |
| --- | --- | --- |
| New Delhi, South Delhi, Chandni Chowk, Delhi Sadar, Karol Bagh | [Seven-seat Delhi proxy and nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-delhi-proxy-2026-11) | All 70 corrected ACs conserved. 13 legal splits unresolved; 39 of 42 place checks match. Includes new Outer/East proxy files so the partition stays coherent. |
| Baramulla, Ladakh | [Source footprints and nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-jk-source-footprints-2026-11) | Existing polygons independently rebuilt; historical transfers, contested sectors and cross-edition overlaps remain. Source revisions are 2022, not survey dates. |
| Pondicherry | [Later-map footprint and nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-puducherry-2026-11) | 22 components and 59 official institution controls checked. Exact historical Yanam and disputed territory remain unresolved. |
| Andaman & Nicobar Islands, Lakshadweep | [SRTM reference land and nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-islands-srtm-2026-11) | Source-era land, not exact 2004 shorelines. Original SWBD rings recovered; Barren repair and omitted small islets are documented. Existing 2026 land edition stays available. |
| Almora, Nainital | [Nightlights only](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-eastern-panels-2026-11) | Existing checked panels reused. Approximate historical split; boundary reproduction terms unresolved. No hosted geometry or trace coordinates. |
| Tehri Garhwal, Garhwal | No complete-seat download | All 168 former-Tehri villages retained; 14.331 sq km of foreign-unit leakage removed. The historical Dehradun perimeter, forest allocation and Bah Bazar discrepancy still prevent whole-seat publication. |

The previous 529-identity reconstruction/retained/coarse series is unchanged. Additional alternatives are not added to that count as exact historical recoveries. `seat-assessment.csv` lists all 14 identities once; source-specific releases retain dates, attribution and uncertainty flags.

Every released footprint has original DMSP 1992-2013, original VIIRS 2012-2025, Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025 in separate harmonized columns, and January-October 2026 monthly and partial-year VIIRS. Native 2012 VIIRS covers April-December. The partial-year composite uses cloud-free-observation weights per pixel. No absent source year is extrapolated. Fixed boundaries are used across years, not an assertion that each year's electoral map was identical.

Separate code rereads raster windows, checks pixel centres with Shapely, and recomputes all metrics for all 115 annual sources and all 11 monthly/composite cases per region. New releases cover 14 footprints, including the two additional Outer/East Delhi alternatives: 1,610 annual and 154 monthly/composite checks. CSV/Parquet columns, geometry flags and exported hashes are checked. Numerical agreement does not prove historical boundary accuracy. All 310 earlier download records remain unchanged.

Reproduce with [the generic numerical verifier](../../../../scripts/verify-research-nightlights.py), [Delhi builder](../../../../scripts/build-delhi-whole-ac-proxy.py), [J&K builder](../../../../scripts/build-jk-source-footprints.py), [Puducherry workflow](../puducherry-later-map/) and each release's source inputs and instructions. The eastern release documents why an exact public boundary rebuild is unavailable. Code is in GitHub; data files are release assets.

All 161 released files were downloaded without credentials and matched their sizes and SHA256 hashes. The five `*-public-download-verification.json` reports record those public transport checks, including evidence files and source bundles.

To finish the western pair, obtain an identifiable closed municipal perimeter for the order's historical reference, establish all F4 forest components and eight unknown-lineage units, and reconcile Bah Bazar with the official extent. A georeferenced unidentified line or area-matched buffer is insufficient. Recheck official membership, village conservation, external map controls and a gap/overlap-free union before calculating additional whole-seat panels. The current partial artifacts withhold 95.394 sq km and leave another 256.202 sq km of approximate forest assignment; the urban omission is material for nightlights.

The [western source follow-up](../western-followup-2026-11/) locates three candidate village matches already within the draft Garhwal polygon and confirms that the saved forest masks do not bound all uncertainty. Both complete-seat publication gates remain closed.
