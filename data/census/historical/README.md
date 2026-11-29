# Historical state boundaries and district snapshots

[Choose a year and version](https://yashveeeeeeer.github.io/india-geodata/historical-states/). A new [2001 state GIS edition](corrected-2001/README.md) supplies 35 state/UT polygons in GeoJSON, GeoPackage and GeoParquet, labelled **approximated**. It reuses existing DataMeet district geometry and reviewed SRTM island land. Seven original district-map editions cover 1941-2001 and remain unchanged. Exact-day national geometry is not supplied.

The [registry](../../../docs/historical-states/registry.json) separates source years, eight selected legal events, enactment dates, notification dates and entity/name validity intervals. It is not every boundary change. `valid_from` is inclusive and `valid_to` exclusive; null means not established, not unlimited validity. Entity/name intervals do not establish geometry validity. All geometry validity dates remain null.

## Existing downloads and inspection

All 21 original assets remain at [release `census/historical`](https://github.com/yashveeeeeeer/india-geodata/releases/tag/census/historical), unchanged: `India-State-Districts-{year}.parquet`, `.geojsonl.7z` and `.pmtiles`. All seven Parquet files were downloaded and their SHA-256 hashes matched the inspected local copies on 29 November 2026. The other formats retain their links; their contents were not independently revalidated here.

| Year | Rows | Named groups | Unassigned rows | Distinction |
|---|---:|---:|---:|---|
| 1941 | 431 | 29 | 0 | Administrative divisions, not a state/UT inventory; two invalid geometries |
| 1951 | 348 | 37 | 14 | Includes foreign territories and special areas |
| 1961 | 382 | 28 | 18 | Includes special areas and Sikkim |
| 1971 | 357 | 31 | 0 | Includes Arunachal Pradesh and Mizoram labels before their 1972 UT event |
| 1981 | 413 | 31 | 1 | One unassigned polygon |
| 1991 | 478 | 32 | 12 | Uttaranchal, Chhattisgarh and Jharkhand absent |
| 2001 | 594 | 35 | 1 | All three appear; Delhi district shapes displaced |

Counts describe source labels, not verified legal state counts. [Inspection JSON](snapshot-inspection.json) records fields, hashes, identities, district lists, null records, bounds, components, overlaps and area checks. Areas use EPSG:6933 in square kilometres and describe generalized source geometry, not official land areas.

Dropping null state labels loses 2,189.53 sq km of source coverage in 1991 and 1,520.91 in 2001. The nine 2001 Delhi-labelled polygons lie at 69-73 E, 13-16 N. The unassigned polygon contains the independently sourced [IMD New Delhi station](https://metnet.imd.gov.in/imddir/obs_result_details.php?field1=42182). [Issue #87](https://github.com/yashveeeeeeer/india-geodata/issues/87) tracks these unresolved defects. No automated reassignment is endorsed.

The source describes representation-only maps and modern-India clipping for 1941-1971. A dissolve cannot recover historical national borders. Existing [island, enclave and territorial-display limitations](../../electoral/historical-review/source-search-2026-11/README.md) remain unresolved. The independent city probes are placement checks, not complete geographic validation.

## Between-census test: 9 November 2000

[India Code](https://www.indiacode.nic.in/indiacode/handle/123456789/2000?view_type=browse) gives Uttaranchal's creation as **9 November 2000**, under S.O. 950(E), dated 20 October 2000. The earlier September notification named 1 November; it is not the final effective date. The [Governor's introduction](https://governoruk.gov.in/about-department/introduction/) confirms 9 November. Its page publication date is not the creation date.

The 1991 source places Dehradun in Uttar Pradesh; the 2001 source places it in Uttaranchal. An independent [municipal coordinate](https://nndehradun.uk.gov.in/nagar-nigam-dehradun/) matches these labels. The 2001 state contains 13 district records, consistent in count with [section 3 of the Act](https://www.indiacode.nic.in/indiacode/bitstream/123456789/2000/1/A2000-29.pdf). Source labels Garhwal and Uttarkashi differ from the Act's Pauri Garhwal and Uttar Kashi; matching labels does not verify the lines.

The 1991 Uttar Pradesh geometry differs from the union of 2001 Uttar Pradesh and Uttaranchal by 2,636.25 sq km in symmetric difference. This may include digitization differences and other changes, not measured error against an authoritative historical map. Neither snapshot proves the precise lines on the creation date. The selector never backdates a snapshot or substitutes the nearest year for a requested day.

The **1 January 2007** Uttaranchal-to-Uttarakhand event is [name-only](https://www.indiacode.nic.in/indiacode/handle/123456789/2047?view_type=browse). Renaming alone does not create a different geometry.

## Reuse locally

```bash
gh release download census/historical --repo yashveeeeeeer/india-geodata --pattern '*.parquet' --dir source-snapshots
python -m pip install geopandas pyarrow shapely pyproj
python scripts/inspect-historical-states.py --source-dir source-snapshots --report inspection.json --local-derivatives local-research
```

Optional outputs contain one source-label dissolve and one source-coverage union per year, with unassigned rows retained separately. Two invalid 1941 features receive `make_valid` only in local derivatives; originals remain unchanged. Non-polygonal repair remnants are omitted. No simplification, snapping, guessed attribution or coastline substitution is applied. Reconstructed unions must match repaired source coverage within 0.000001 sq km; pairwise overlaps remain recorded. This verifies internal bookkeeping only. Local candidates are not new approved downloads, and source-specific reuse terms still apply.

## Other existing references

[Reference inventory](reference-inventory.json) records the inspected national and state files. [Country outlines](../../administrative/country) include composite, SOI and OSM versions without verified historical validity intervals. [State references](../../administrative/states) include LGD (36 rows), SOI (40 rows including four disputed-area labels), Bhuvan (37 rows retaining separate Dadra and Nagar Haveli / Daman and Diu), and DataMeet (36 rows). Their identities constrain possible vintages, but do not prove when the lines applied. Reuse requires source-specific terms and geographic checks.

The four existing district CSVs remain unchanged: `District_Timeseries_1951-2024.csv`, `District_splits_and_carveouts_1951_to_2024.csv`, `New_districts_created_1951_to_2024.csv` and `District_name_changes_1951_to_2021.csv`. They provide administrative history, not replacement polygons for every change.

## Provenance and terms

The maps were digitized by [India State Stories, FLAME University](https://www.indiastatestory.in/datadownloads), using the Administrative Atlas of India, and distributed through [ramSeraph's historical release](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/historical). Retain attribution and source terms. The publisher currently requests verified-email access to its map folder; no access was requested or sign-in bypassed.

The repository previously labelled this collection CC0. That declaration remains in `metadata.json` as `legacy_repository_license`, but source-specific evidence establishing public redistribution rights for these maps was not found. No new derivatives of those FLAME map files are hosted. The separate 2001 state edition uses DataMeet and USGS/NASA inputs with documented terms. Existing URLs and original bytes remain intact.

The separate [India State and District Evolution Database](https://doi.org/10.7910/DVN/D1AGUR), by Shivakumar Jolad, Madhav Singh and Mehr Kalra, carries CC BY 4.0. Its public API at version 1.1, published 30 September 2026, contains four XLSX data files and four PDF codebooks, **no geometry files**. This license does not establish terms for the older map mirrors. Research access and redistribution are separate questions.

Remaining scope: exact-date geometry; unlisted reorganisations and boundary adjustments; post-2001 transitions; independent component validation; historical coastlines; and source-specific redistribution evidence. Nationwide daily coverage remains unsupported.

## Correction status

The new 2001 edition avoids the displaced Delhi inset and the unassigned, also-displaced Delhi outline. It retains the original archive as a separate version. The older sources still require independent placement and source-term checks; see [the remaining record-level findings](corrected-2001/remaining-source-findings.json). The 1971 label is a source edition, not a verified effective date for the later UT names.
