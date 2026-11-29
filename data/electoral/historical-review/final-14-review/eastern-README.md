# Almora and Nainital nightlights

Five numerical products for two fixed research footprints with 2004 parliamentary identities. Boundary geometry is not included.

| Product | Coverage | Files |
| --- | --- | --- |
| Original DMSP | 1992-2013; satellite-year composites retained | CSV, Parquet |
| Original VIIRS | 2012-2025; 2012 is April-December | CSV, Parquet |
| Harmonized | DMSP-like 1992-2024; VIIRS-like 1992-2025 | CSV, Parquet |
| VIIRS monthly | January-October 2026 | CSV, Parquet |
| VIIRS partial-year | January-October 2026 composite | CSV, Parquet |

Use `region_id` with year and, for original DMSP, satellite. Do not treat different satellites or sensor scales as interchangeable. Empty 2025 DMSP-like cells are intentional. The 2026 composite is partial-year and uses the recorded observation weighting; it is not an annual total.

The same approximate geography is used for every year: six 2011 district shells, an interpreted 1981 historical split and documented whole Bastiya. Registration has kilometre-scale uncertainty. These are research estimates, not certified boundaries or measurements on each year's actual electoral map.

All ten data files are unchanged from the checked local build. An independent audit recomputed 230 annual and 22 monthly/partial polygon results. Packaging matches all 252 audit records to these tables and verifies every CSV/Parquet column and checksum. Numerical agreement does not establish boundary accuracy.

The historical split's redistribution terms remain unresolved, so this release supplies statistics, methods and hashes without maps, geometry or trace coordinates. The upstream handbook supplies a reference map, not an identical GIS download. See `SOURCES.md` and `provenance.json`.

`downloads.json` lists the five products in both formats. `verification.json` records the compact audit. `SHA256SUMS.txt` checks every other file in this release.

The repository script `scripts/package-eastern-research-panels.py` reproduces this packaging from the pinned local build and checks. It does not calculate rasters, reconstruct the private trace or upload files.
