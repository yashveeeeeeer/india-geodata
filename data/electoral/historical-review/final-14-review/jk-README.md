# Baramulla and Ladakh -- fixed source footprints

Two separate research footprints for the 2004 parliamentary seat identities. The source files were revised in 2022; their survey dates are unknown. These are not exact 2004 extents or a seamless historical PC partition.

Baramulla reuses 62 PMGSY blocks and 32.963 sqkm of existing DataMeet geometry to fill interior omissions, including a populated 31.988 sqkm hole. Its outer edge is unchanged. Ladakh reuses 31 PMGSY blocks; repairs to two tiny self-intersections change the source union by 0.087 sqm.

Both geometries were rebuilt independently from original source bytes. All 1614 Baramulla and 729 Ladakh operational habitation points are covered. Separate map and place checks support broad placement; they do not verify every edge. Historical-transfer labels and contested sectors remain explicit in the review.

The two footprints overlap each other by 0.641 sqkm. Baramulla overlaps the existing Srinagar edition by 80.463 sqkm. Ladakh overlaps existing Udhampur by 129.467 sqkm, Srinagar by 1.521 sqkm and Anantnag by 0.108 sqkm. Do not sum these editions as a mutually exclusive national partition. No neighbour polygon was clipped to manufacture agreement.

Files: boundary GeoParquet/GeoJSON; original DMSP 1992-2013; original VIIRS 2012-2025; separately labelled Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025; January-October 2026 monthly and partial-year VIIRS. Annual 2012 VIIRS covers April-December. The partial-year product is cloud-free-observation weighted per pixel. All 230 annual and 22 monthly/partial checks were independently recomputed.

[PMGSY source](https://geosadak-pmgsy.nic.in/OpenData): Government Open Data License India, Ministry of Rural Development. Reused Baramulla interior pieces retain [DataMeet CC BY-SA 2.5 India](https://github.com/datameet/maps/tree/master/parliamentary-constituencies). See SOURCE_TERMS.md, geography-review.md and the machine-readable verification records.

Rebuild from the original archives and `source-blocks.csv` with [build-jk-source-footprints.py](https://github.com/yashveeeeeeer/india-geodata/blob/main/scripts/build-jk-source-footprints.py). Use the original PMGSY and DataMeet source files linked above.
