# Historical archive replacement review

Checked 29 November 2026. Original archives and previously shared download URLs are unchanged.

**Follow-up:** [Seven retained-framework PCs](remaining-31/README.md), [three J&K PCs](remaining-24/README.md) and [two Goa research reconstructions](goa-2004/README.md), each with matching nightlights, supplement the reconstructions below. Current research coverage is **524 of 543** identities in the 2004 roster, with **19 unverified gaps**. [Current coverage](goa-2004/current-coverage.csv) and [remaining work](geographic-followup-2026-11/assessment.csv) distinguish reconstructed geometry from later geometry representing a retained framework. The original audits remain unchanged for reproducibility. Identity coverage is not a measure of boundary accuracy.

| Archive | Existing geographic alternative | Finding |
|---|---|---|
| ECI AC, 4,109 records | [Corrected AC source ZIP](https://uva.theopenscholar.com/files/sandip-sukhtankar/files/ac_all_final_april_2012.zip) | All state/AC keys and normalized names match. Rubbersheeted research geometry, not an exact or certified boundary. |
| ECI PC, 543 records | [338 PCs in 16 states](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-28-v3/india-pc-pre2008-reconstructed.parquet) plus [174 post-2000 PCs](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v6/india-pc-post2000-reconstructed.parquet) | Same-seat coverage for 512 of the 543 seats in the 2004 roster. These are unions of corrected ACs using reviewed statutory membership, not copies of the original PC coordinates. |
| Earlier reorganised states | [174 pre-2000 PCs](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v6/india-pc-pre2000-reconstructed.parquet) | Bihar 54, Madhya Pradesh 40 and Uttar Pradesh 80. A different numbering/geographic edition, not another 174 seats in the 2004 roster. |

The original PC coordinates are broadly geographically placed. They match all 543 numbered seats in ECI's 2004 roster, including two reviewed spelling variants. They do **not** have the AC archive's displacement. However, the datum is undocumented, nine polygons are invalid, and some placement comparisons disagree substantially. Against a separate DataMeet state reference, Lakshadweep's intersection-over-union is about 0.042 and Puducherry's about 0.530. The 338 original/reconstructed PC comparisons also differ, especially in some cities. Neither comparison establishes which boundary is legally or positionally correct. Assigning EPSG:4326 would therefore document a hypothesis, not verify the archive.

The state reference is used only for placement diagnostics. It is a different vintage; coastlines, water, disputed areas and the 2000/2014/2019 state changes require care. Reference noncoverage and polygon interior voids are recorded, not labelled as proven historical gaps. Area calculations use repaired projected copies. Original and published geographic coordinates remain untouched.

The corrected AC alternative also has positional limitations: state-union intersection-over-union is about 0.683 in Goa and 0.728 in Delhi. In the five states used for the additional PC reconstructions it ranges from 0.918 to 0.962. Identity coverage and verified membership do not establish positional accuracy. Compare boundary versions when results depend on small urban seats or border pixels.

## Remaining work

The [baseline gap list](pc-reconstruction-gaps.csv) contains 31 seats. Successive reviews resolve ten through unchanged geometry and panel reuse. [Remaining unverified](remaining-24/assessment.csv): Goa 2, J&K 3 (Baramulla, Jammu, Ladakh), Uttaranchal 5, Delhi 7, Andaman & Nicobar Islands, Daman & Diu, Lakshadweep and Puducherry.

- For states with compatible corrected ACs, establish the period-specific AC-to-PC composition in the applicable order, check every numbered member and name, then dissolve those existing polygons. Do not trust the source parent-PC field. Validate unique seat counts, the complete AC partition, geometry validity, union equality, overlap and independent placement before adding a new edition.
- J&K's corrected source has 76 of the 87 numbered seats; 74 and 78-87 are absent. Earlier hill geometry is also missing: pre-2000 Uttar Pradesh PCs 1-4 and 85 cannot be reconstructed from Uttarakhand's later 70-seat map. Resolve those source/framework gaps before claiming complete coverage.
- The original PC archive may supply some remaining geometry, but it needs datum evidence and seat-level comparison with independent contemporary maps or statutory descriptions. Resolve the island discrepancies and document any coordinate transformation and residual error. Geometry validity or a new `.prj` alone is insufficient.
- The pre/post-2000 derivatives cover 1977-1999 and 2001-2008 respectively. Transition-year 2000 needs election-date-specific review. These files do not establish pre-1977, post-2008 or later redelimited boundaries.

## Nightlights and reproducibility

[Choose a boundary and product](https://yashveeeeeeer.github.io/india-geodata/nightlights/). All 210 earlier data files retain their URLs and checksums. The two additional PC editions have native DMSP, native annual VIIRS, both harmonization methods in separate columns, monthly VIIRS 2026 and January-October 2026 partial-year VIIRS, in CSV and Parquet. The historical boundary stays fixed across the raster years; this is not an election-year boundary panel.

The additional 348 boundary records contain 189 distinct geometries. Every polygon was checked against the union of its recorded AC members. Statistics are computed once per distinct geometry and reused for the 159 identical geometries shared between editions. The build reuses all 115 verified annual India crops and the ten existing monthly inputs. See [the incremental method and commands](../../remote-sensing/nightlights-boundaries/HISTORICAL.md).

Re-run this audit with [audit-historical-archives.py](../../../scripts/audit-historical-archives.py), supplying the retained originals, corrected AC source, existing reconstructed PCs, reorganisation outputs and ECI 2004 PDF/text. [audit.json](audit.json) pins inputs and reports checks; the CSVs provide identities, exclusions and diagnostic measurements. The 2004 roster is checked by state, seat number and normalized name; Solapur/Sholapur and Palamu/Palamau were also visually reviewed on physical PDF pages 93 and 99.

Corrected geometry credit: Sandip Sukhtankar and Manasa Patnam. Their [source terms](https://uva.theopenscholar.com/sandip-sukhtankar/data) allow research use with credit and request that improvements be shared. This does not establish a blanket commercial-use licence. ECI archive terms remain undocumented. Each raster product retains its own terms.
