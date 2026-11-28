# Historical PC map review

**Later follow-up:** [Two Goa research reconstructions](../goa-2004/README.md) raise coverage to 524 of 543 identities. [19 remain unverified](../geographic-followup-2026-11/README.md). The 24-seat review and its checks below are retained as the earlier release record.

Checked 29 November 2026. Three of the 24 previously unresolved seats now have screened research alternatives: **Srinagar, Anantnag and Udhampur**. Together with the previous releases, coverage is **522 of 543 identities (96.1%)** in the 2004 roster. **21 remain unverified.** This is identity coverage, not a measure of boundary accuracy.

[Boundaries and all five nightlights products](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-jk-2026-11) use unchanged DataMeet 2019 polygons and previously published values. Select **2004 reference -- 3 J&K PCs** on the [boundary](https://yashveeeeeeer.github.io/india-geodata/electoral/) or [nightlights](https://yashveeeeeeer.github.io/india-geodata/nightlights/) page. These are later research polygons representing a retained framework, not exact historical surveys or certified boundaries. Original archives and existing URLs remain unchanged.

## Evidence and checks

The [ECI consolidated order](https://www.eci.gov.in/Documents/Delimitation/DelimitationofParliamentaryAssemblyConstituenciesOrder-2008%28English%29.pdf), physical page 166, retains the 1976 J&K PC schedule and fixes its district extents at 1 August 1975. The three numbered identities match the 2004 roster. District histories document the later splits. The [Reasi Census handbook](https://censusindia.gov.in/nada/index.php/catalog/529/download/1764/DH_2011_0120_PART_B_DCHB_REASI.pdf), physical page 15, also records village transfers within the combined Udhampur/Doda reference territory. Sources, dates, hashes and interpretation are in [provenance.json](provenance.json).

Separate SOI administrative polygons already in INDIA_GIS provide the placement comparison. Their district unions overlap the candidate PCs by 96.3%, 98.1% and 97.2% intersection-over-union; centroid differences are approximately 0.27, 0.26 and 0.74 km. The retained [reference subset](reference-districts.parquet) makes this comparison reproducible. These are broad placement checks, not accuracy certification. Differences are retained and quantified, rather than adjusted away. The ECI 2014 polling map corroborates relative partitions but has no coordinate grid.

The near-identical Census 2011 polygons for Srinagar and Anantnag are not counted as independent support. Some SOI and Bhuvan outlines also coincide. The original ECI coordinates and Susewind candidates disagree; they are recorded as diagnostics and are not published as verified replacements. No datum label has been changed on the originals.

Verification checks identities, valid and nonempty geometry, unique keys, overlap, reference noncoverage, GeoJSON/Parquet agreement, every retained table value and all raster years. A separate pixel-centre containment calculation checks **345 annual polygon/raster combinations and 33 monthly/partial-year combinations**. See [verification.json](verification.json) and the [public file checks](public-verification.json).

Native DMSP covers 1992–2013 with satellite-year observations kept separate. Native annual VIIRS covers 2012–2025; 2012 is April–December. Harmonized files keep Li's DMSP-like 1992–2024 and Chen's VIIRS-like 1992–2025 series separate. VIIRS 2026 covers January–October, with monthly and partial-year files. These are fixed-boundary series, not election-specific maps for every observation year.

## Remaining 21

| Seats | Finding and required verification |
|---|---|
| Goa: Panaji, Mormugao | Official 1989 membership is known; corrected AC coordinates are displaced. Validate the original PC partition or georeference historical ACs using independent controls and held-out residuals. Check all 40 ACs. |
| Delhi: all 7 | The official 2004 table splits 13 ACs. Obtain historical polling-area or metropolitan-unit geometry, or a georeferenceable historical PC map. Whole-AC unions are insufficient. |
| Uttaranchal: all 5 | An [official 2007 map](https://ceo.uk.gov.in/document-category/01-tehri-garhwal-seat-bye-election-2007/) confirms the layout but lacks coordinate controls. Original PC/AC membership comparisons disagree, particularly Hardwar. Resolve seven split ACs and verify all five partitions geographically. |
| J&K: Baramulla, Jammu, Ladakh | Reconcile the 1975 district extents with administered electoral coverage. Broad district comparisons disagree; national display territory cannot establish electoral coverage. |
| Andaman & Nicobar Islands | Official 2001 maps located. Verify all islands and the pre-tsunami coastline; current candidates differ in component coverage. |
| Daman & Diu | The DataMeet polygon omits Simbor, shown in the official 2001 map. Daman also differs materially from the SOI outline. Verify all three components before rebuilding. |
| Lakshadweep | Similar total area hides component and placement differences. Match named islands and islets to the 2001 handbook; distinguish land from lagoons. |
| Puducherry | Overall agreement hides a large Yanam discrepancy. Verify all four regions and their enclaves separately. |

The [24-seat assessment](assessment.csv) and [543-seat cumulative coverage](current-coverage.csv) give the exact identities. No speculative geometry or matching nightlights is published for these exclusions. Private historical datasets with redistribution restrictions were not used.

The follow-up [individual source search](../source-search-2026-11/README.md) checks all remaining 21 seats, DDL, FLAME and other publishers. Publicly accessible candidates were downloaded for research regardless of whether we can host copies. The downloaded alternatives have unresolved geographic discrepancies, so coverage is unchanged.

## Reproduce

Run from the repository root, using the existing cache and the dependencies in `requirements-constituency-data.txt`:

```powershell
python scripts/package-reviewed-pc-reuse.py --cache PATH_TO_CACHE --evidence data/electoral/historical-review/remaining-24 --output OUTPUT_DIRECTORY --release-url https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-jk-2026-11
python scripts/verify-reviewed-pc-reuse.py --cache PATH_TO_CACHE --evidence data/electoral/historical-review/remaining-24 --build OUTPUT_DIRECTORY
```

The packager reuses the existing subset operation; the verifier uses direct point containment rather than the production rasterizer. Source hashes, table equality and raster checks must pass before publication. Geometry is DataMeet Trust, CC BY-SA 2.5 India. The SOI comparison subset retains its publisher's CC0 terms and attribution; ECI and Census documents are cited, not relicensed or redistributed.
