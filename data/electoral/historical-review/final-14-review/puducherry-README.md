# Puducherry -- later-map research footprint

One fixed whole-UT footprint for the 2004 Pondicherry seat identity. This is a later-map proxy, not a recovered exact 2004 boundary. The Census 2001 distinction between 17 sqkm counted Yanam and 13 sqkm disputed territory remains unresolved.

The geometry retains 18 DataMeet non-Yanam components, adds one 0.024 sqkm corroborated enclave, and uses the Government of Puducherry's 2017-18 mapped administrative lines to refine southern Yanam. All 22 components are valid, nonoverlapping; all 59 separately located official institution controls are included. Map curves and short closing chords remain approximate.

Files: boundary GeoParquet/GeoJSON; original DMSP 1992-2013; original VIIRS 2012-2025; separately labelled Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025; January-October 2026 monthly and partial-year VIIRS. Annual 2012 VIIRS covers April-December. Harmonized products are separate columns, not an unlabelled sensor splice.

Every product uses the same geometry. The 2026 partial-year value uses cloud-free-observation weighting per pixel; it is not a complete-year observation. A separate audit recomputed all 115 annual and 11 monthly/partial polygon checks. Existing panels were reused without recalculation. CSV/Parquet pairs and file hashes were checked.

Sources: [DataMeet](https://github.com/datameet/maps/tree/master/parliamentary-constituencies), [approved Puducherry maps](https://dste.py.gov.in/pczma/Map.html), [DSTE reproduction policy](https://dste.py.gov.in/copyright-policy). The active policy and the maps' Government of Puducherry administrative-line attribution were independently reviewed. Other map layers are not included. Read SOURCE_TERMS.md and the verification records before reuse.

[Rebuild and independently check the boundary](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/electoral/historical-review/puducherry-later-map). Code and input subsets are kept in GitHub.
