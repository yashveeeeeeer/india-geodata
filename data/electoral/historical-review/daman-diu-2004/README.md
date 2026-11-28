# Daman & Diu: 2004 PC reference

One **approximate research extent**, including Daman, Diu/Ghoghla, Pani Kotha and Simbor. It uses later source geometry and includes tidal and water areas. It is not an exact 2004 shoreline, land-only mask or certified electoral boundary.

[Boundaries and matching nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-daman-diu-2026-11) are supplied as GeoJSON/GeoParquet and CSV/Parquet. Choose **2004 reference -- Daman & Diu research (1 PC)** on the [boundary page](https://yashveeeeeeer.github.io/india-geodata/electoral/#historical-pc-daman-diu-2004) or [nightlights page](https://yashveeeeeeer.github.io/india-geodata/nightlights/). Existing downloads remain unchanged.

## Sources and method

Sections 4 and 9 of the [1987 Reorganisation Act](https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc/1987.18.pdf) establish the two districts as one whole-UT PC. The ECI 2004 roster identifies U04 PC 1. The [2001 handbook](https://censusindia.gov.in/nada/index.php/catalog/27707/download/30876/DH_25_2001_DAM.pdf) maps Simbor; the [2011 Diu handbook](https://censusindia.gov.in/nada/index.php/catalog/367/download/1116/DH_2011_2501_PART_B_DCHB_DIU.pdf), physical page 19, records unchanged district/taluka jurisdiction during 2001-2011. These support the historical identity, not a shoreline survey date.

The build unions existing SOI Daman and Diu district polygons from INDIA_GIS. The Diu source has two generalized Simbor components. One existing Bharatmaps/Parivesh coastal polygon, objectid 7088, restores approximately 337 square metres of the fort outline outside the district envelope. No hand tracing, coordinate shift or buffer expansion is used. Seven small coastal polygons check Simbor coverage; their archive's Gujarat tag is not used as evidence of electoral membership.

Separate verification checks identity, source conservation, four components, valid geometry, zero district overlap, all seven coastal pieces and file-format agreement. Four held-out grid crossings on each of two official June 2026 CZMP sheets test registration. Across 66 separate inland/northern-boundary/shore samples, the largest distance is 316 metres; manual reading adds approximately 35-90 metres of uncertainty. The [NCSCM fort location](https://dwiep.ncscm.res.in/Island/IslandDetails/INDD002) remains 16 metres outside the mapped outline, and this discrepancy is retained. Neither point nor polygon was moved. The other two named island points are contained.

These checks support broad research placement. Map sources can share lineage; this is not an independent land survey. Daman's wider tidal foreshore explains much of its difference from DataMeet. Simbor channels and Diu harbour are generalized. Exact coastline, small-islet land area and legal marine jurisdiction remain uncertain. See [provenance](provenance.json), [map samples](map-boundary-samples.json) and [geometry checks](geometry-verification.json).

## Nightlights

The unchanged aggregation pipeline uses the same fixed research extent for every year:

- Native DMSP: 1992-2013, retaining 34 satellite-year records.
- Native VIIRS: 2012-2025; 2012 covers April-December.
- Harmonized: Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025, in separate columns.
- VIIRS 2026: January-October monthly data and an observation-weighted partial-year composite.

All 115 annual and 11 monthly/composite polygon-raster comparisons passed the separate pixel checks. Only this new extent was calculated, using cached verified rasters. The [footprint comparison](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-daman-diu-2026-11/footprint-sensitivity.csv) reuses published DataMeet panels: native annual VIIRS sums are about 4.9-6.9% higher here. That is a footprint effect, not temporal growth or evidence that one sensor is more accurate.

## Reproduce

Code: [boundary build](../../../../scripts/build-daman-diu-historical-pc.py), [separate geometry checks](../../../../scripts/verify-daman-diu-historical-pc.py), [packaging checks](../../../../scripts/package-daman-diu-historical-nightlights.py) and [footprint comparison](../../../../scripts/compare-daman-diu-footprints.py). Input subsets, map coordinates and hashes are in this folder.

```sh
python scripts/build-daman-diu-historical-pc.py --existing-registry EXISTING_GEOMETRY/editions.json --output BUILD
python scripts/verify-daman-diu-historical-pc.py --build BUILD --output data/electoral/historical-review/daman-diu-2004/geometry-verification.json
python scripts/build-historical-nightlights.py --geometry BUILD/geometry --cache CACHE --original-build ORIGINAL_BUILD --verified-build VERIFIED_BUILD --output BUILD
python scripts/build-viirs-partial-year.py --geometry BUILD/monthly-geometry --monthly VERIFIED_MONTHLY --output BUILD/monthly-panels
python scripts/package-daman-diu-historical-nightlights.py --build BUILD --output RELEASE --release-url RELEASE_URL
python scripts/compare-daman-diu-footprints.py --release RELEASE --original-release ORIGINAL_RELEASE --extended-release EXTENDED_RELEASE
```

The derivative retains the source publisher's CC0 mirror terms and attribution to Survey of India, Bharatmaps/Parivesh and ramSeraph. The separate DataMeet comparison retains CC BY-SA 2.5 India. Raster-specific terms continue to apply.
