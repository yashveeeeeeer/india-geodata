# Further checks of existing historical PC sources

Checked 29 November 2026. This follow-up reuses the [seat-level assessment](../geographic-followup-2026-11/assessment.csv), downloaded candidates and local administrative files. Coverage remains **525 of 543 identities in the 2004 roster**. The remaining 18 are seven Delhi seats, five Uttaranchal seats, Baramulla, Jammu, Ladakh, Andaman & Nicobar Islands, Lakshadweep and Pondicherry. This is identity coverage, not a percentage measure of geographic accuracy.

No boundary or nightlights file is added by this source review. Existing downloads remain unchanged. Later coastlines may support a clearly labelled fixed research footprint, but do not establish an exact 2004 shoreline.

| Existing source | What the new check establishes | What remains |
|---|---|---|
| [ML InfoMap's 2004 PollMap catalogue](https://purl.stanford.edu/qr255jh4074) | Public metadata identifies a relevant pre-delimitation dataset. File downloads require Stanford access. | It was not acquired; no accessible institutional copy is available for this work. |
| [IPUMS 2004 district GIS](https://international.ipums.org/international/resources/gis/geo2_in2004.zip) | The public archive contains 590 district records. The Mahe-labelled polygon is misplaced and about 139 sq km; it has no intersection with the local SOI Mahe reference. | Do not treat the year label or valid geometries as verified PC coverage. IPUMS describes these as generalized statistical boundaries. |
| [Puducherry's approved coastal maps](https://dste.py.gov.in/pczma/Map.html) | Ten official sheets downloaded unchanged. Coordinate grids provide controls absent from the earlier notional Census maps. | Coastal map coverage, municipal versus district lines, inland enclaves and shoreline date must be checked separately. |
| [J&K Administrative Atlas](https://censusindia.gov.in/nada/index.php/catalog/26/download/24/AA_2011_Jammu_Kashmir.pdf) | The 1981-divisions map labels grey areas as data unavailable. The Kupwara and Punch handbooks supply further notional maps. | A fill edge does not establish administered electoral coverage. Reconcile dated geographic controls with the applicable 1975 district extents. |
| [Delhi's 2002 electoral-roll archive](https://ceodelhinet.nic.in/ceodelhiweb/Electoralroll_2002.aspx) | A historical official archive exists, but the inspected landing pages expose no ready boundary GIS. | The 13 split ACs still need historical polling-area or metropolitan-unit geometry. No voter records were collected. |
| [Contemporaneous Uttaranchal illustration](https://www.mapsofindia.com/parliamentaryconstituencies/parliament-mapping/uttaranchal.htm) | The 2003-04 illustration shows five PCs and explicitly says it is not to scale. | It cannot resolve coordinate placement or the seven split ACs. |

DDL's [2001 handbook map](https://census.devdatalab.org/district-handbooks-archive/2001/) credits corrected FLAME-derived geometry. The inspected page did not expose a new GIS download. A separate [research replication README](https://www.uh.edu/~aszabo2/README.pdf) covers 15 other states and supplies no replacement for these 18 seats. Existing-source searches remain bounded findings, not proof that no suitable data exists elsewhere.

## Island candidates now acquired

[Lakshadweep](https://doi.org/10.3974/geodb.2019.02.18.V1) contains 28 valid polygons, totalling 31.093 sq km. Its [Kiltan polygon](https://doi.org/10.3974/geodb.2019.02.03.V1) is closed and agrees broadly with the existing NCSCM shoreline segments: median distance 15.35 m, 95th percentile 68.80 m. It does not resolve the northern reef locations INLK001/INLK002, several tiny-islet identities or shoreline dates. [Andaman/Nicobar](https://doi.org/10.3974/geodb.2019.02.50.V1) contains 211 valid polygons, totalling 7,361.321 sq km. Of 64 parseable official island-directory locations, 63 fall within 100 m of candidate land; the last is 103.3 m away. That limited point screen cannot establish complete island coverage or a pre-tsunami coastline. These existing sources remain research candidates, not accepted PC replacements.

The source [sharing policy](https://geodoi.ac.cn/WebEn/paper.aspx?Id=51e79bfc-d251-4214-964c-28b3896e6472) permits download and research use with citation, but separately governs redistribution and new compilations. The archives are retained privately; the links above lead to their publisher. ISRO's [coastal viewer](https://vedas.sac.gov.in/coastal-env/index.html) advertises 2004-06 and 2014-16 high-tide-line WMS layers. A public vector download was not established.

## What the controlled Puducherry maps resolve

The approved sheets say mapped during **2017-18**, under the **2011 CRZ notification**. The notification year is not an observation date. Independent graticule registration confirms their usefulness as geographic controls, but numerical registration residuals do not measure boundary accuracy.

- **Yanam:** the approved map's solid grey symbol is explicitly a district boundary. SOI excludes a southwest Iskitippah land point by about 297 m and an eastern-island interior point by 157 m. IPUMS excludes the latter by 585 m. DataMeet fits three northern edge samples within 23-56 m, but its southern envelope extends beyond the mapped outline through additional water and land. River jurisdiction and historical applicability remain unresolved. Allow approximately 20-40 m for manual point reading, in addition to unknown source-map error.
- **Puducherry:** one 0.0240 sq km enclave near 79.7923 E, 11.8842 N appears in SOI and the official coastal map but is absent from DataMeet. Another 0.0179 sq km SOI piece is not drawn on that map and remains disputed. The detailed sheet frames contain only 43.58% of DataMeet's Puducherry area; eight of its twelve parts lie wholly outside them.
- **Karaikal and Mahe:** their frames contain at most 91.82% and 84.45% of the candidate area. Western Karaikal pieces and northern Mahe require full-region references. Frame inclusion is an upper bound, not a claim that every included boundary was verified.

The remaining work is specific: obtain the underlying official Yanam district polygons or dated jurisdiction evidence, verify the two small Puducherry pieces and inland enclaves, and check the uncovered Karaikal/Mahe edges. Do not shift polygons, infer river ownership or add every SOI component by assumption. Calculate a new panel only for an accepted geometry change.

## Reproduction

[Source receipts](source-receipts.json) record the checked archives and maps. [Screening results](screening-summary.json), [Yanam controls](yanam-controls.json), [14 map samples](yanam-samples.json) and [regional checks](puducherry-regions.json) retain the measured evidence. Original third-party maps and geometry are not included in this review.

Structural checks can be repeated on an extracted source polygon shapefile with GeoPandas:

```sh
python inspect_geometry.py PATH_TO_ORIGINAL_POLYGON_SHP --archive PATH_TO_ORIGINAL_DOWNLOAD
```

Reproduce the Yanam distances with NumPy, GeoPandas and pyproj, using the unchanged DataMeet, SOI and IPUMS inputs:

```sh
python recheck_yanam.py --datameet-shp india_pc_2019.shp --soi-parquet SOI_Districts.parquet --ipums-zip geo2_in2004.zip
```

Original archives and existing panels remain unchanged. Current downloads remain in the [electoral selector](https://yashveeeeeeer.github.io/india-geodata/electoral/) and [nightlights selector](https://yashveeeeeeer.github.io/india-geodata/nightlights/).
