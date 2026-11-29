# Historical source verification

Checked 29 November 2026. Existing polygons, maps and raster caches were reused. Source archives remain unchanged. These checks distinguish a usable research footprint from an exact historical boundary; successful raster aggregation does not establish boundary accuracy.

The collection now covers **529 of 543 historical seat identities with research geometry**, plus two separate current-land alternatives. This is identity coverage, not an accuracy percentage. Fourteen historical gaps remain: Delhi's other five seats; Baramulla and Ladakh; Tehri Garhwal and Garhwal; local-only Almora, Nainital and Pondicherry files; and the two historical island coastlines. The [seat-level status](status.csv) distinguishes their remaining work.

New files: [Outer/East Delhi boundaries and all nightlights versions](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-delhi-2026-11) and [Jammu boundaries and all nightlights versions](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-jammu-2026-11). Both are separately labelled coarse research editions. Existing URLs are preserved. All 50 release assets were downloaded anonymously and matched local sizes and SHA256 hashes; the 290 earlier panel download records are unchanged.

The three new footprints passed **345 annual and 33 monthly/partial checks**, with separate raster-window and temporal recalculation. Native DMSP, native VIIRS, Li DMSP-like and Chen VIIRS-like remain distinguishable; January-October 2026 is partial-year. [Delhi reproduction](reproduce-delhi.md) and [Jammu reproduction](reproduce-jammu.md) provide code and input locations.

## Delhi

Outer Delhi and East Delhi pass the independent geographic screen only as **coarse 2004-reference research footprints**. The original coordinates are unchanged. Their original datum remains undocumented; EPSG:4326 is a working interpretation, not a coordinate correction. Fine polling-area splits remain unverified.

| Seat | Evidence | Decision |
|---|---|---|
| Outer Delhi | Approximate whole-region map IoU 0.891; about 99.04 sq km symmetric disagreement. Independent locality checks support broad placement. | Coarse research only. |
| East Delhi | Northern and eastern map interiors are 96.17% and 97.39% included. A second, gridded 2005 east-bank map is 96.94% included. These are partial, one-way comparisons, not whole-seat IoU. | Coarse research only. |
| South Delhi | Diagnostic map IoU 0.584; about 68.98 sq km symmetric disagreement. | Withheld. |
| Delhi Sadar | Diagnostic map IoU 0.515; about 19.82 sq km symmetric disagreement. | Withheld. |
| New Delhi, Chandni Chowk, Karol Bagh | Existing Red Fort and Paharganj membership conflicts remain. | Withheld. |

The CEO's [2004 composition](https://web.archive.org/web/20111006180007id_/http://www.delhi.gov.in/DoIT/DoIT_CEO/parliamentary.pdf) supplies identities and split polling-station ranges. The CSDS Data Unit's Map 12.1 in *Delhi: Urban Space and Human Destinies* (2000, printed page 213) supplies a contemporary cartographic comparison. Its registration uses an independent state perimeter; nearest-line residuals do not measure internal boundary accuracy. The separate [East Delhi administrative map](https://content.scirp.org/pdf/jgis20110100002_48095461.pdf), Figure 2, has a printed graticule and a 2005 reference date. It corroborates part of East Delhi, not the entire PC.

The source-stroke separations reach 2.37 km for both accepted research footprints. These are selected-anchor comparisons, not length-weighted error estimates or confidence bounds. Urban nightlights may be sensitive to the uncertain edges. Original ECI/DataMeet archive terms remain undocumented; this review does not invent an open licence. No book scan or source-map image is republished.

## Dehradun and the Garhwal split

The acquired [1971 Survey of India guide map](https://www.antiquemapsandprints.com/products/dehra-dun-dehradun-guide-map-clement-town-uttarakhand-survey-of-india-1971-p-6-112544) supports part of the later cantonment boundary. Five held-out habitation controls give 498 m RMSE; 17 marked boundary pillars lie a median 94 m and maximum 450 m from the unchanged later polygon. A separate calculation reproduced these distances.

This does not verify the whole historical cantonment. The western FRI/Prem Nagar component and the complete 31.08 sq km statutory municipality remain unresolved. The 37.27 sq km town total includes outgrowths and cannot substitute for the municipality. A separate inset obscures part of the main-map footprint.

All 168 transferred villages already have exact historical code lineage and reusable polygons. Forest territory still prevents completion of Tehri Garhwal and Garhwal. The 1991 Chamoli handbook reports F4 as 10,264.80 hectares (102.648 sq km); a later map-colour diagnostic covers only 18.78 sq km and overlaps existing village polygons. Modern forest units also disagree and share source lineage. Neither colour segmentation nor scaling to the tabulated area is a verified replacement.

## Jammu and Kashmir

Jammu passes the independent screen only as a **coarse fixed research footprint**. The unchanged DataMeet base is unioned with two existing PMGSY Rajouri blocks, Nowshera (4348) and Qila Darhal (7934). This adds 146.169 sq km, including a populated omission, without removing base area or changing the retained internal PC edges. The result is one valid polygon; inherited neighbour overlap is below 0.1 square metre. Source file revisions are 2019 and 2022, not survey dates.

The added sector extends west of the coarse CIA 2004 reference stroke by 9.303 sq km and the approximate UN 2011 line by 20.626 sq km, with maximum widths of 1.363 and 1.794 km. Full outer-edge sample separations reach 6.256 km. These comparisons do not establish exact administered extent. Another 101.569 sq km of the addition intersects an unlabelled Bhuvan unit, so village identities do not certify the complete forest perimeter. Rewar remains a minor internal-edge discrepancy; Nah, Mandhera and Kanah retain location/identity ambiguity. All four raw settlement failures are preserved in the review. The 595/599 matches are not an accuracy percentage.

The parliamentary schedule retains district territories as they stood on **1 August 1975**. The [2007 district reorganisation schedule](https://www.rbi.org.in/SCRIPTs/BS_FemaNotifications.aspx?Id=3810) moved named villages across those earlier district lines. Modern district names therefore cannot independently establish historical PC membership. Earlier modern-union overlap figures remain geometric diagnostics, not proof that the published retained PC is wrong.

Official 2011 Ganderbal and Srinagar indexes preserve six old Baramula village codes in the later districts. However, SOI labels for Ranbirgarh and Panji Nara lie about 1.75 km and 2.78 km outside their Bhuvan namesake polygons. Their identities are useful; these displaced geometries cannot prove a whole-village error in the published Srinagar footprint.

The new Jammu University service fills a populated internal omission in the PMGSY Baramulla candidate, but its overall footprint omits other settlements and has unresolved administered-territory extent. Ladakh likewise lacks verified complete electoral extent. No forest edge, display outline or CRS relabelling is accepted as an electoral boundary.

The JSON reports retain the measured results and failed controls. `evidence-receipts.json` records source-report hashes; source-map originals remain in the local research archive.
