# Remaining historical PCs: 2004 reference

Reviewed 29 November 2026. Seven of the 31 baseline gaps now have a verified research alternative: Arunachal West, Arunachal East, Mizoram, Nagaland, Sikkim, Chandigarh and Dadra & Nagar Haveli. Together with the earlier reconstructions, coverage is **519 of 543 identities**. The [assessment](assessment.csv) records all 31 decisions; 24 remain unverified.

[Boundaries: GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-retained-2026-11/india-pc-historical-retained-2004.parquet) | [GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-retained-2026-11/india-pc-historical-retained-2004.geojson) | [Nightlights files](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-retained-2026-11)

These are unchanged DataMeet 2019 polygons representing a retained 2004 constituency framework. They are approximate research geometry, **not a 2004 survey or certified boundaries**. `verified_election_year` is 2004; `geometry_source_reference_year` is 2019. No broader historical applicability is inferred from the nightlights years. Geometry credit and terms: DataMeet Trust, [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/).

## Verification

The ECI 2004 roster verifies the seven state/seat identities. The [2008 consolidated order](https://www.eci.gov.in/Documents/Delimitation/DelimitationofParliamentaryAssemblyConstituenciesOrder-2008%28English%29.pdf) retains Arunachal's 1989 composition (physical page 42), and lists the same single-seat units before and after delimitation (page 6). The source documents, hashes and page references are in [provenance.json](provenance.json).

Each published polygon is identical to its existing prepared geometry. All seven are valid, with unique keys and no material inter-seat overlap. Arunachal's two PCs were compared with unions of the 60 corrected ACs assigned by the 1989 order and with Susewind's 2014 PC map. The other territories were compared with Census 2011 district unions. The broad placement gate requires intersection-over-union of at least 0.90 and centroid separation below 5 km. This is a research screening rule, not a survey accuracy standard. Reference differences remain, particularly around the Chandigarh and Dadra & Nagar Haveli borders. The report records uncovered reference area instead of calling it a proven gap.

All five panel products reuse existing values: native DMSP, native annual VIIRS, both harmonizations in separate columns, monthly VIIRS and January-October 2026 partial-year VIIRS. Every retained source column is checked for exact equality in CSV and Parquet. A separate point-containment calculation checks all seven polygons against all 115 annual rasters and the ten monthly inputs, including the observation-weighted partial-year composite: **805 annual and 77 monthly/composite checks**. Existing download URLs are unchanged.

## Exclusions

| Seats | Why publication is withheld |
|---|---|
| Goa: Panaji, Mormugao | The 31 January 1989 Gazette establishes AC membership, but the corrected AC map is displaced and the original PC placement/datum is unverified. |
| Delhi: all 7 | The CEO's 2004 table splits 13 ACs between PCs. Whole-AC dissolves would be wrong. Historical polling-area/metropolitan geometry or a verified historical PC map is needed. |
| Uttaranchal: all 5 | ECI 2004 volume III splits ACs 13, 14, 15, 16, 18, 36 and 64 across PCs. Hardwar uses whole ACs 19-27, but its candidate extent still disagrees with an independent district reference. |
| J&K: all 6 | The retained 1976 framework is documented, but candidate maps disagree. Verify the 1975 district extents, complete historical AC geometry, and treatment of unassigned/disputed areas. |
| Andaman & Nicobar, Daman & Diu, Lakshadweep, Puducherry | Island/enclave and coastline differences remain unresolved. A later single-seat map does not establish the historical land footprint. |

Original archives remain untouched. [Candidate comparisons](candidate-comparisons.csv) are diagnostics, including failed candidates. LGD and DataMeet maps often share geometry and are not treated as independent corroboration. Historical district maps also disagree; they are not assumed to be ground truth.

## Reproduce

Use the existing local build cache and `INDIA_GIS`; no raster download or production rebuild is required. Paths below are arguments, not prescribed directory names.

```sh
python scripts/build-retained-historical-pc.py --cache CACHE --output OUTPUT --release-url https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-retained-2026-11
python scripts/verify-retained-historical-pc.py --cache CACHE --local-gis INDIA_GIS --build OUTPUT
```

Publication requires `publication_gate: passed` in `retained-verification.json`, followed by anonymous download size/SHA-256 checks. Full code: [packaging](../../../../scripts/build-retained-historical-pc.py), [independent verification](../../../../scripts/verify-retained-historical-pc.py).
