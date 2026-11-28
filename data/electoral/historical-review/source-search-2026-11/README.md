# Search for existing historical PC boundaries

**Later geographic checks:** [Two Goa PCs now have research reconstructions and matching nightlights](../goa-2004/README.md); [19 remain unverified](../geographic-followup-2026-11/README.md). The search records below describe the candidates before that follow-up.

Checked 29 November 2026. All **21 unresolved identities** in the 2004 roster were searched by name, including alternative spellings. [seat-search.csv](seat-search.csv) records each search and the next verification step; [sources.json](sources.json) distinguishes usable existing data, access leads, different boundary versions and unsuitable substitutes. This is a documented search, not proof that no other source exists.

**No additional boundary passed verification in this search.** Coverage remains 522/543 identities, not 96.1% positional accuracy. Existing [boundary and nightlights releases](../remaining-24/README.md) are unchanged. No duplicate panel was calculated and no speculative download was added.

Research use and public hosting are separate decisions. Publicly accessible candidates were downloaded and inspected locally, including non-commercially licensed data. A restriction on hosting copies is not a reason to exclude a source from research. Restricted university datasets still require authorized access. Publisher links are retained.

## DDL and FLAME

[Development Data Lab's SHRUG documentation](https://docs.devdatalab.org/SHRUG-Construction-Details/shrug-open-source-polygons/) explicitly excludes its constituency maps from the open polygon release. Its administrative polygons and AC identifiers are useful inputs, but identifiers do not supply the split geometry needed here. DDL also says its published satellite statistics use proprietary geometry; they cannot replace our panels on different polygons without reconciliation.

[FLAME University's India State Stories](https://www.indiastatestory.in/datadownloads) supplies historical state/district maps and district histories. The seven map editions from 1941 to 2001 already exist in INDIA_GIS and our [historical release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/census/historical). They are not historical PC maps. The newer [ISDED 1872-2025 database](https://doi.org/10.7910/DVN/D1AGUR) carries CC BY 4.0 terms. The direct Harvard file API returned HTTP 403 during this review, so its complete file inventory was not inspected. These terms must not be assumed to establish the licence of every older mirrored map.

The [DDL handbook archive](https://census.devdatalab.org/district-handbooks-archive/2001/) credits FLAME and says it made map corrections. The inspected page supplies rendered SVG map paths; a downloadable corrected GIS dataset was not identified. Obtaining that dataset and its correction log is a worthwhile next step, not an automatic rejection of the source.

## Findings

| Seats | Existing-source result | Before any addition |
|---|---|---|
| Panaji; Mormugao | Original ECI PCs and corrected ACs already local. Downloaded Billion Ballots candidate has a displaced Goa union: SOI comparison IoU 0.699 and centroid difference 9.13 km. Boundaries.in lists Goa as coming soon. | Resolve placement and verify 1989 membership, all 40 ACs and the internal PC partition. |
| New Delhi; South Delhi; Outer Delhi; East Delhi; Chandni Chowk; Delhi Sadar; Karol Bagh | Existing ECI PC archive; Billion Ballots historical maps; Boundaries.in Delhi AC archive. A research report also displays the seven old PCs. | Resolve the 13 split ACs using the 2004 CEO composition. Obtain GIS/provenance and verify the internal lines, not just the Delhi outline. |
| Tehri Garhwal; Garhwal; Almora; Nainital; Hardwar | Official 2007 PC map already located; corrected source includes Manasa Patnam's Uttaranchal work. Boundaries.in lists Uttarakhand live. | Verify five PC partitions, seven split ACs and geographic controls. Same-source republications are not independent placement evidence. |
| Baramulla; Jammu; Ladakh | DDL/FLAME district inputs and DataMeet PCs already local. A published EAC-PM study constructs Ladakh from Leh and Kargil, but no downloadable derivative was identified. | Establish 1975 district extents and electoral coverage. Check administered territory separately from national display territory. |
| Andaman and Nicobar Islands | Official 2001 Census maps and the administrative atlas provide historical island references. | Identify all components and pre-tsunami coastline placement. Existing generalized outlines are insufficient. |
| Daman and Diu | Census maps show Simbor; NCSCM provides an island reference for St Anthony of Simbor. | Verify Daman, Diu and the complete Simbor enclave, not just the fort island. |
| Lakshadweep | Downloaded IRD reef shapefiles and the Billion Ballots candidate. | IRD's eight layers contain 2012 records, about 10.38 sq km marked land and five invalid source features: incomplete coastal reference data. Billion Ballots covers about 660.71 sq km, inconsistent with the intended land footprint. Neither is a complete verified 2004 PC replacement. |
| Pondicherry | Official 2001 Census and Puducherry regional maps found; local district candidates already exist. | Verify Yanam, Mahe, Karaikal and Pondicherry separately, including enclaves. |

[Billion Ballots](https://billionballots.com/about/) reports its own corrections and asks users to contact the author before map reuse. Its publicly served [2004 TopoJSON](https://data.billionballots.com/data/processed/pc_boundaries_2004.topojson?v=261ceaaac7-202611282046) was downloaded for research: 543 unique identities, all valid geometries. All 21 target PCs were compared with local candidates; nine seat/state unions were checked against SOI references. This is an existing research candidate, not a verified replacement. The public page explicitly describes Delhi and Uttarakhand internal lines as approximate even though the file's per-seat approximation fields are blank for these seats.

Goa/Delhi candidate unions have about 0.93/3.73 sq km of within-layer overlap; the Uttaranchal union has 9.13 sq km. Their SOI union IoUs are 0.699, 0.727 and 0.941. These are screening discrepancies, not measurements of exact historical error. Daman and Diu has three components but still needs component-level validation (SOI union IoU 0.883). No datum was corrected or boundary accepted merely because a file loaded successfully.

[Boundaries.in](https://boundaries.in/terms.html) directs bulk-data requests to its author and requires sign-in for map access; its published limitations describe displacement in the common pre-2008 source. No sign-in was bypassed and no messages were sent to publishers.

The [1977 parliamentary GIS catalogue](https://geodiscovery.uwm.edu/catalog/princeton-dctd96kg917) lists the relevant historical names but explicitly marks access restricted. A 1977 label alone also does not establish the later 1989 Goa or post-2000 Uttaranchal framework. The [skthewimp build script](https://github.com/skthewimp/india-constituency-maps/blob/main/scripts/build.py) copies coordinate rings from the same PC_Data archive and writes a WGS84 projection file. It does not independently correct their placement.

## Local checks and follow-up

[local-checks.json](local-checks.json) records source hashes and 21 comparisons using the 1981, 1991 and 2001 FLAME files. For example, their Lakshadweep unions each have only one component; Andaman and Nicobar has two. Their Ladakh district unions are about 181,000-182,000 sq km and need territorial reconciliation. These observations prevent treating the files as exact PC replacements; they do not reject their intended historical overview use.

Reproduce with the existing dependencies in requirements-constituency-data.txt:

```powershell
python data/electoral/historical-review/source-search-2026-11/inspect_sources.py --admin-releases PATH_TO_INDIA_GIS/indian_admin_boundaries/releases --pc-parquet PATH_TO_CACHE/boundary-nightlights/geometry/pc_boundaries.parquet --reef-zip PATH_TO_Lakshadweep-8.zip --historical-topology PATH_TO_bb-pc-2004.topojson --eci-states PATH_TO_INDIA_GIS/maps/eci/PC_Data/States --output local-checks.json
```

The reef ZIP is available from [DataSuds](https://dataverse.ird.fr/api/access/datafile/38685); its [source and terms](https://doi.org/10.23708/OCEC0S) remain attached to that product. The script reads sources without changing them, uses make_valid only in memory, and exports diagnostics, not geometry.

Next: resolve the downloaded candidates' discrepancies and obtain other existing corrected maps and provenance from the identified publishers. Check seat names/counts, legal framework, coordinates against genuinely separate references, validity, overlaps and missing components. Only if those routes fail should new geometry be constructed. Reuse existing nightlights for identical verified polygons; rebuild and independently check raster aggregation only for changed polygons. Keep original archives and existing URLs. Any decision to host a third-party copy must separately retain its applicable reuse terms.
