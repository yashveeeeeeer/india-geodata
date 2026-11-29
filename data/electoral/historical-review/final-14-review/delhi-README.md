# Delhi whole-AC cartographic proxy

Seven fixed research footprints, separate from the existing Outer/East Delhi edition. This is a cartographic sensitivity product, not completed 2004 boundaries.

Statutory splits within 13 ACs are unresolved; all 70 AC polygons are retained. The affected ACs are: 1, 2, 3, 4, 8, 12, 54, 55, 58, 61, 62, 65, 69. Their 315.58 km² full-AC envelope is an unresolved-area indicator, not actual error or a confidence interval. Bapu Dham and Moti Bagh remain in PC1 instead of PC2; a Sadar Bazar label lies 157 m outside PC6, beyond that envelope. Of 42 broad locality checks, 39 match. That fraction is not a boundary accuracy estimate. The affine's held-out state-outline p95 is 803 m; internal edges and original datum remain unverified.

| Product | Coverage | Rows |
|---|---|---:|
| Original DMSP | 1992-2013, satellite-specific records retained | 238 |
| Original VIIRS | 2012-2025 | 98 |
| Harmonized | Li DMSP-like 1992-2024; Chen VIIRS-like 1992-2025 | 238 |
| Monthly VIIRS | January-October 2026, partial-year | 70 |
| Partial-year VIIRS | January-October 2026, observation-weighted composite | 7 |

The DMSP-like and VIIRS-like columns use different scales. The 2026 monthly series is not the annual background-masked product. Observed negative monthly radiance is retained. Independent recomputation passed 805 annual and 77 monthly/partial-year checks; numerical agreement does not resolve boundary uncertainty.

Use all seven proxy polygons together. Mixing its central five with the retained Outer/East edition creates 18.21 km² of overlap. Previous boundary and panel URLs are unchanged.

Reproduction code is in [India GeoData](https://github.com/yashveeeeeeer/india-geodata/tree/main/scripts): `build-delhi-whole-ac-proxy.py`, the existing preparation/annual/monthly builders, `verify-research-nightlights.py`, `extend-research-nightlights-checks.py` and `package-public-research-nightlights.py`. See BUILD_COMMANDS.md. The portable input ZIP has no source map images, PDF copies or map-trace vertices. Original sampled validation receipts are preserved in their own ZIP; extended checks are explicitly labelled.

Credit Sandip Sukhtankar and Manasa Patnam for corrected AC geometry. Research use and attribution terms, reference-source rights and nightlight-product terms remain separate. This package grants no blanket licence. See SOURCE_TERMS.md, boundary-sources.json and the independent review.

Documented research-use permission covers this derivative; it is not a blanket redistribution licence. See source-terms-review.json for the author page, snapshot hash and permission summary. No original source map is reproduced.

The geometry and all ten panel files are byte-identical to the verified build. Their legacy geometry_status wording "13 split ACs omitted" means the statutory splits within those ACs were unresolved, not that any AC polygons were removed. The corrected description above governs this edition. Frozen audit reports and reproduction metadata retain their original wording and hashes as history. Current public approval and review evidence are pinned to the actual included files. See scope-clarification.json.
