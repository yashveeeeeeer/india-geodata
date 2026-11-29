# Official mining layers: source assessment

Checked on 29 November 2026. The [PM GatiShakti Public / UGI portal](https://ugi.pmgatishakti.gov.in/) works in a normal browser with authorized sign-in. The earlier HTTP 403 came from automated public-page requests and did not establish that the portal was unavailable. All three mining layers, totalling 39,675 records, have now been captured and validated from live query responses. [Public download derivatives and a map preview](https://yashveeeeeeer.github.io/india-geodata/mining/) retain source IDs and coordinates while omitting contact and lessee-name fields. Public redistribution terms remain unverified.

## Verified live layers

Open **Visualization Map**, then **Layers > Add Dataset**. Search **lease** in the catalogue. The Ministry Of Mines supplies these three records:

| Exact catalogue label | Displayed total records |
| --- | ---: |
| Existing major lease concession | 2,575 |
| Existing minor lease concession | 36,864 |
| Auctioned /Reserved mineral blocks | 236 |

These are catalogue counts observed on the check date, independently matched by downloaded records in all three layers. This verifies completeness against the observed portal inventory, not every real-world lease in India. For the major-lease layer, **Details** shows EPSG:4326, quarterly update frequency and security classification **Public**. Created-on and temporal-extent fields are blank. The displayed bounds are west 68.5789, south 8.1799, east 93.5932 and north 34.088 degrees. Usage License, Data Sharing Policy, data source, lineage, accuracy and completeness fields are blank. A quarterly frequency does not establish the last actual update.

The major-lease **Query Builder** exposes `mine_code`, `mineral_na`, `end_use`, `mode_of_gr`, `mine_name`, `state`, `district`, `ibm_regist`, `method_of_`, `region`, `psu_privat`, `name_of_as` and `ministry_o`. A live feature popup also exposes lease area, concession type, location and other attributes, including fields labelled `D1920 2223` and `CS 2223`. No unit or authoritative definition for those two fields was shown. A period in a field label is not a dataset update date. No current operating-status field was verified.

To inspect an individual lease, use **Toolbox > Query Builder**, select the major-lease layer, choose a field, operator and an offered value, then Submit. Collapse the toolbox to see the selected geometry and click it for attributes. **Toolbox > Extraction** also accepts a state, district and selected layer; an Odisha / Kendujhar query completed and rendered features. No national vector-download control was found in the inspected catalogue, feature popup, Query Builder or Extraction interfaces. This is a result of this inspection, not a claim about every account or portal function.

The [23 October 2025 CHEMEXCIL circular](https://chemexcil.in/circulars/launch-of-pm-gatishakti-public-through-unified-geospatial-interface--ugi-:-regarding/6523/5b99d71451487b68f29c983a18df0503.html) describes self-registration, two-factor authentication and an NDA. Its [attached concept note](https://chemexcil.in/uploads/files/Concept_Note_on_mechanism_of_sharing_data_analytics_reports_with_private_entities_%282%29.docx) was downloaded and read: it describes PDF analytical reports and KML of the planned project. That does not establish export of all underlying lease polygons or permission to mirror them publicly. Public security classification is not, by itself, a redistribution license.

## Verified national major-lease capture

Normal signed-in Query Builder responses contain original EWKB geometry in `geom.value`, with SRID 4326, even though the report's CSV export omits that field. Response bodies were saved through the browser Network panel and decoded locally using the format implemented by the portal's downloaded client. Embedded integrity digests were verified. No authentication was bypassed or request modified outside the portal UI.

Three queries covered the layer: `district = 'Kendujhar'` returned 18 records, `district != 'Kendujhar'` returned 2,554, and `state = 'GUJARAT'` returned 442. The last query recovered three records with null district names; its other 439 complete records matched the earlier responses exactly. Combined coverage is every source `gid` from 1 through 2575 in `india_major_lease_2022`.

Validation found 2,575 nonempty MultiPolygons, 211,806 vertices including ring closures, 2,547 valid geometries and 28 invalid source geometries. There were no exact duplicate geometries. GeoPackage and GeoJSON round trips retained every coordinate unchanged. Private district files cover 185 state/district label groups, including an unassigned group for the three null district records. Original spellings and source fields were preserved. See the [validation summary](ugi-validation-summary.json).

Mine-click WMS responses also contain geometry, but its detail changes with map scale. A wider view returned up to 50 features with substantially simplified outlines. Those responses were excluded from the full-detail dataset. The query geometry is not evidence of cadastral accuracy, a recent survey, current lease validity or operating status. Source `lease_area` units and the actual update date remain unverified.

The complete original capture remains private, including contact fields. [Published derivatives](ugi/README.md) retain all source polygons and IDs with a documented field whitelist. Redistribution terms remain unverified; no open license is claimed. This is a verified account-level capture, not a provider-supported public GIS export.

## Verified minor-lease and auction-block captures

The same normal Query Builder workflow captured 36,864 minor concessions and 236 auctioned/reserved blocks. The minor state queries returned 22,855 records for `state = 'RAJASTHAN'` and 14,009 for its complement. Every source `gid` from 1 through 36864 is present. Auction category queries returned 1 record for `mineral_ca = 'CL'` and 228 for its complement. A state query recovered seven null-category records in Goa and Uttar Pradesh; 210 repeated complete records matched exactly. Every auction `gid` from 1 through 236 is present.

| Layer | Nonempty MultiPolygons | Source-invalid geometry | Exact duplicate geometry groups | District groups |
| --- | ---: | ---: | ---: | ---: |
| Minor concessions | 36,864 | 15 | 84 pairs, retained under distinct IDs | 204 |
| Auctioned/reserved blocks | 236 | 3 | 0 | 83 |

The minor EWKB embeds EPSG:4326. Auction WKB has no embedded SRID, and its catalogue CRS, projection, datum and extent fields are blank. Private combined-file and GeoJSON outputs use an explicitly documented WGS84 working assignment for the longitude/latitude coordinates; an additional native GeoPackage retains undefined CRS. The auction datum remains unverified. All original coordinates and GeoJSON properties round-trip exactly, with SQLite and ZIP integrity checks passing. Source-invalid and duplicate geometries were preserved, not repaired or removed. Four auction records have null district values and remain in unassigned groups.

Minor `shape_leng` agrees with planar length in geographic degrees, not metres. Source area fields are retained without claiming a universal unit. A positional check against an existing local state reference flags 128 minor and one auction representative points outside their named states, mostly near boundaries. The reference's date and accuracy were not independently established, so these flags do not prove source errors. No features were moved or relabelled. See the [all-layer validation summary](ugi-all-layers-validation-summary.json).

## Downloadable community archives checked

Actual GeoParquet assets from the [Indian Land Features mining release](https://github.com/ramSeraph/indian_land_features/releases/tag/mining) were downloaded and opened. The release assets were uploaded on 10 March 2026; that is an archive upload date, not the original data date.

| Asset | Features and geometry | Integrity and limitations |
| --- | --- | --- |
| [NGDR_Major_Mining_Leases_2022.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/NGDR_Major_Mining_Leases_2022.parquet) | 2,578; 2,346 Polygon and 232 MultiPolygon; OGC:CRS84 | 3,132,568 bytes; 26 invalid geometries; 5 duplicate geometries; unique `gid`; no null or empty geometry |
| [NCOG_Major_Mining_Leases.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/NCOG_Major_Mining_Leases.parquet) | 3,346 MultiPolygon; OGC:CRS84 | 3,722,385 bytes; 22 invalid geometries; 1 duplicate geometry; unique `gid`; no null or empty geometry |

SHA-256, matching the release asset digests:

```text
25f9f8926af2814edda91787088b8a0ee3ac55967a21623bab68c39add12656d  NGDR_Major_Mining_Leases_2022.parquet
180c7623430ba7080970035358d3110348364c133d44c9b9faa559cb846835ac  NCOG_Major_Mining_Leases.parquet
```

The NGDR archive bounds match the displayed UGI bounds after rounding. A named-mine check matched its mine code, name and lease-area value to the live UGI popup. However, its 2,578 features differ from the live catalogue's 2,575, and the live popup has additional period-specific fields. These checks support related provenance, **not exact equivalence**. Neither archive is presented here as a current UGI export. Original geometry was not repaired or replaced. Source area fields are retained as supplied; their units were not established from the inspected archive metadata.

The [community license note](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md) dedicates the compiler's rights under CC0 and requests attribution to DataMeet and original government sources. It does not independently establish all underlying government rights or UGI redistribution permission. These archives are linked for source evaluation, not mirrored or relicensed by this repository. They also contain contact fields that are unnecessary for route screening.

## What official publications establish

- The [Ministry of Mines release of 16 August 2022](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1852286&lang=2&reg=48) describes IBM's work with BISAG-N on two layers: mineral concessions (existing leases and auction-granted composite licences) and successfully auctioned blocks awaiting lease execution. It reports approximately 3,154 working and non-working leases/auctioned blocks over 297,200 hectares, then under validation. These are historical figures, not a current layer inventory. They do not describe only operational mine footprints.
- A [2026 Madhya Pradesh presentation hosted by the Ministry of Mines](https://mines.gov.in/admin/storage/ckeditor/03_1767944676.pdf#page=6), PDF page 6 (printed slide 5), shows **Major Mineral Concession leases / Mining Leases** and **Auctioned/Reserved Mineral Blocks**. The latter includes **Auctioned Mining Leases (Where Lease Deed Not Executed)**; the following composite-licence label is partly cut off. The state screenshot separately shows lease, buffer and mining-asset categories. These are observed labels from a State Master Plan screenshot, not verified names or availability in the live public UGI portal. The presentation depicts block/lease areas; it does not provide a downloadable geometry schema or establish the precise public layer a particular user has seen.
- The [5 December 2025 Rajya Sabha answer, question 702](https://sansad.in/getFile/annex/269/AU702_kJOGjz.pdf?source=pqars) describes public access through self-registration and two-factor authentication, with query-based analytical reports from selected layers. Access to reports does not establish a public bulk GIS export or permission to redistribute underlying geometry.

## IBM public alternatives checked

| Source | What is established | Remaining limitation |
| --- | --- | --- |
| [Mineral Economics Division](https://ibm.gov.in/IBMPortal/pages/Mineral_Economics), mining lease directory | Lease location, area, lessee and grant/execution/term information; page describes paid hard-copy access | No verified public national vector download or open redistribution terms |
| [Mining lease distribution, 31 March 2023 (provisional)](https://ibm.gov.in/writereaddata/files/17149918876638b30f3dcd104_Tables_ML_Data_.pdf) | Actual four-page PDF inspected: 3,007 leases and 282,356.54 hectares, summarized by state, area class, sector and mineral; excludes atomic, hydrocarbon energy and minor minerals | Statistical tables, without feature geometries; this is not the requested GIS layer |
| [Mineral Map Cell](https://www.ibm.gov.in/IBMPortal/pages/MINERAL_MAP_CELL_) | Multi Mineral Leasehold maps at 1:50,000; major-mineral leases excluding coal, atomic and minor minerals; page describes hard-copy map sales | Published map descriptions are not national downloadable GIS or an open data license; historical sheet dates vary |
| [Mining Tenement System](https://www.ibm.gov.in/IBMPortal/pages/MINING_TENEMENT_SYSTEM_PROJECT) | Operational systems covering concession-related administration | System/module availability does not establish an openly downloadable national lease layer |

Mineral resources, deposits and occurrences are separate evidence of geology. They cannot be substituted for a mine's operating footprint or a concession boundary. No occurrence data is represented as a mines layer here.

## Published alternative and unresolved scope

The [India Maus v2 selection](README.md) is an openly licensed, imagery-based 2019 mining land footprint product. It is a separate product from the government concessions and auction-block layers. The full upstream file and actual India records were downloaded and validated; the public data license is CC BY-SA 4.0.

National capture and geometry validation are complete for all three observed layers: 2,575 major leases, 36,864 minor leases and 236 auctioned/reserved blocks. [Issue #85](https://github.com/yashveeeeeeer/india-geodata/issues/85) remains open for source-specific redistribution terms, a provider-supported public export, actual update dates, authoritative field units and the auction datum. Positional review flags remain unresolved. No provider was contacted. [Public derivatives](ugi/README.md) now provide exact source geometry with contact and lessee-name fields omitted. Original response bytes remain private; publication does not resolve source terms, datum, dates or quality flags.
