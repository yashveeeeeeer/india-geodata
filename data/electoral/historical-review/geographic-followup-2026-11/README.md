# Geographic follow-up: 21 historical PCs

Checked 29 November 2026. Existing files were checked first, including the downloaded 2004 Billion Ballots polygons, IRD's Lakshadweep layers and additional INDIA_GIS administrative/coastal data. **Two Goa PCs, Daman & Diu and Hardwar now have screened approximate research reconstructions; 17 remain unverified.** Current identity coverage is [526 of 543 seats](../hardwar-2004/current-coverage.csv), not a boundary-accuracy percentage. Original archives and previous panels remain unchanged.

[Panaji and Mormugao boundaries and matching nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-goa-2026-11) reuse existing taluka and island polygons. The [Goa review](../goa-2004/README.md) records the official membership, positional limits and aggregation checks. No new hand-drawn geometry was used.

[Daman & Diu](../daman-diu-2004/README.md) adds the whole-UT 2004 identity using existing district and coastal polygons, including Simbor and Pani Kotha. The footprint includes tidal/water areas and is not an exact historical shoreline. Its matching nightlights passed 115 annual and 11 monthly/composite checks.

## Exclusions

[Hardwar](../hardwar-2004/README.md) uses an unchanged existing district polygon, with official whole-district membership and independently checked broad placement. Its matching nightlights passed all 115 annual and 11 monthly/composite checks. The remaining four Uttaranchal PCs still need verified historical internal divisions.

[The island land edition](../islands-land-2026/README.md) supplies separate 2026 OSM footprints and matching nightlights for Andaman & Nicobar Islands and Lakshadweep. Historical shorelines and minor-islet completeness remain unresolved. These are current-land alternatives, not two completed historical replacements.

| Seats | Evidence and remaining check |
|---|---|
| Delhi: New Delhi, South Delhi, Outer Delhi, East Delhi, Chandni Chowk, Delhi Sadar, Karol Bagh | The 2004 framework splits 13 ACs. The newly downloaded CEO 2009 report follows the 2008 framework. Historical internal partitions still need official polling-area/metropolitan-unit geometry or a map registered with held-out controls. |
| Uttaranchal: Tehri Garhwal, Garhwal, Almora, Nainital | The official 2007 map supports the relative layout but has no coordinate grid. Seven ACs are split. Verify historical internal divisions before reusing or dissolving polygons. Hardwar is available separately. |
| J&K: Baramulla, Jammu, Ladakh | Additional 1971 district maps and the 2019 ECI map include claimed/display territory. Some SOI references do too. They cannot alone establish administered electoral coverage. The 1971 maps also predate the 1972 Line of Control changes. Resolve geographic scope before clipping or selecting candidates. |
| Andaman & Nicobar Islands | A further source pass acquired 211 existing GeoDOI polygons with broadly consistent island-place locations. Full named/unnamed island coverage and historical shoreline applicability remain unresolved. Verify the inventory and label the chosen shoreline date. |
| Lakshadweep | The further pass acquired 28 GeoDOI polygons including a closed Kiltan outline. The two northern reef locations and several tiny-islet identities remain unresolved. Complete the land inventory and resolve publishing terms; do not dissolve lagoon or conservation zones into land. |
| Puducherry | Controlled official coastal maps now establish specific candidate discrepancies in Yanam and an enclave absent from DataMeet. They cover only part of the other regions. Verify Yanam river/island jurisdiction, the small Puducherry pieces and inland enclaves, western Karaikal and northern Mahe. |

The [21-seat assessment](assessment.csv) retains every numbered identity, its status and exact required checks. [Source receipts](sources.json) preserve URLs and SHA-256 hashes for the additional official documents. The earlier [individual source search](../source-search-2026-11/README.md), including DDL and FLAME, remains applicable. The [further existing-source review](../existing-source-followup-2026-11/README.md) records the new island downloads, controlled coastal-map checks and reproducible candidate failures. It adds no accepted boundary or nightlights panel.

## Reference checks

LGD's four UT PC polygons overlap DataMeet by more than 0.99998 IoU. These are effectively duplicate geometry and are **not independent confirmation**. The [local diagnostics](local-checks.json) also record SHRUG's district areas and component counts. Total area alone cannot validate a coastline: SHRUG's Lakshadweep union is about 83 sq km, while some other candidates omit small islands despite plausible totals.

The downloaded IRD Bitra and Suheli land pieces disagree with the SOI/Datameet placements. Local NCSCM high-tide lines provide a further check for inhabited islands; differences in survey date and the incomplete small-island inventory remain unresolved. No panel is offered as an exact historical replacement for these 17 identities. Two now have separately labelled current-land alternatives and matching nightlights.

The new maps are available from their original publishers, including [ECI's 2019 polling map, physical page 74](https://static.pib.gov.in/WriteReadData/userfiles/PN-23.pdf), [Yanam 2011](https://censusindia.gov.in/nada/index.php/catalog/981/download/36792/DH_2011_3401_PART_B_DCHB_YANAM.pdf) and [Delhi's 2009 report](https://ceodelhi.gov.in/WriteReadData/PastElections/Report%20and%20Statistical%20Details%20General%20Election-2009.pdf). Downloaded originals remain unchanged. Research access and permission to host a copy are recorded separately; neither a repeated source nor an uncertain outline is promoted to a verified boundary.
