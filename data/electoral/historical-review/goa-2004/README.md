# Goa historical PCs

Panaji and Mormugao now have separate **approximate research reconstructions**, checked against the 1989 delimitation amendment and the 2004 election roster. These use existing polygons in INDIA_GIS. They are not exact 2004 coastlines or certified boundaries.

[Boundary files and matching nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-goa-2026-11) are available in GeoJSON/GeoParquet and CSV/Parquet. Choose **2004 reference -- Goa research (2 PCs)** on the [boundary](https://yashveeeeeeer.github.io/india-geodata/electoral/) or [nightlights](https://yashveeeeeeer.github.io/india-geodata/nightlights/) page. Previous downloads and original archives are unchanged.

## Geometry and checks

The [official amendment of 31 January 1989](https://www.goaprintingpress.gov.in/downloads/8889/8889-43-SI-EOG-1.pdf) places ACs 1-19 in Panaji and 20-40 in Mormugao. Their descriptions group into 11 whole talukas. Panaji comprises Pernem, Bardez, Tiswadi, Bicholim and Satari; Mormugao comprises Ponda, Mormugao, Salcete, Sanguem, Quepem and Canacona. [membership.csv](membership.csv) records all 40 ACs and Gazette pages.

The build dissolves the existing SHRUG Census 2011 taluka polygons. Five existing Bharatmaps/Parivesh coastal polygons replace a joined Sao Jorge outline and restore the omitted Pequene island. Sao Jacinto and Anjadip remain in Mormugao. There is no hand tracing or coordinate shift. The original ECI Goa file attaches the two names to the opposite north/south polygons; swapping those labels alone does not resolve its geographic differences.

The [2001 North Goa](https://censusindia.gov.in/nada/index.php/catalog/27708/download/30877/DH_30_2001_NGOA.pdf) and [South Goa](https://censusindia.gov.in/nada/index.php/catalog/27709/download/30878/DH_30_2001_SGOA.pdf) maps support the taluka partition and offshore components. Separate SOI comparisons give intersection-over-union of 0.937 and 0.961 and centroid differences of 0.78 and 0.34 km. The SOI outline misassigns the Usgao/Gangem extent relative to the official Ponda map and omits islands, so it is not treated as ground truth. Tests also check seat identities, every AC, valid geometry, zero overlap, source-component conservation and agreement between file formats.

**Limits:** held-out map-registration residuals are 0.70-1.92 km, so sub-kilometre positional accuracy is not established. Later land footprints omit some water and do not recover the historical shoreline or legal marine jurisdiction. Anjadip's research outline is about 0.434 sq km versus 0.34 sq km in the 2001 village table. Map and vector sources can share base-map lineage; this is a separate research check, not an independent survey. See [provenance](provenance.json), [registration diagnostics](map-registration-diagnostic.json) and [geometry checks](geometry-verification.json).

## Nightlights

Only these two new geometries were aggregated, using the already verified raster cache. The same boundary stays fixed in every year. Native DMSP covers 1992-2013 with separate satellite-year records; native VIIRS covers 2012-2025, with April-December only in 2012. The harmonized file keeps Li's DMSP-like 1992-2024 and Chen's VIIRS-like 1992-2025 series in separate columns. The 2026 files cover January-October, as monthly data and a partial-year composite weighted by cloud-free observations. Annual and monthly VIIRS are processed differently and should be analysed separately.

Separate pixel-centre containment checks passed for all **230 annual** and **22 monthly/partial-year** polygon-raster combinations. CSV/Parquet equality, observation masks, missing years, flags and source hashes also passed. See the [package checks](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-goa-2026-11/verification.json) and [public download checks](public-verification.json). These tests establish aggregation reproducibility; they do not remove boundary uncertainty.

## Reproduce

Install `requirements-constituency-data.txt`. From the repository root, reuse the completed cache, replacing `CACHE` and `OUTPUT` with local paths:

```powershell
python scripts/build-goa-historical-pc.py --existing-registry CACHE/nightlights-extended/geometry/editions.json --output OUTPUT/build
python scripts/verify-goa-historical-pc.py --build OUTPUT/build --output data/electoral/historical-review/goa-2004/geometry-verification.json
python scripts/build-historical-nightlights.py --geometry OUTPUT/build/geometry --cache CACHE/ntl --original-build CACHE/boundary-nightlights --verified-build CACHE/nightlights-extended --output OUTPUT/build
python scripts/build-viirs-partial-year.py --geometry OUTPUT/build/monthly-geometry --monthly CACHE/nightlights-extended/monthly --output OUTPUT/build/monthly-panels
python scripts/package-goa-historical-nightlights.py --build OUTPUT/build --output OUTPUT/release --release-url https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-goa-2026-11
```

Credit: Development Data Lab, Census of India, Survey of India, Bharatmaps/Parivesh and the ramSeraph archive. The derivative retains [SHRUG's CC BY-NC-SA 4.0 terms](https://docs.devdatalab.org/Getting-Started/license/); the coastal and reference subsets retain their publisher's attribution and terms. Original map documents are cited, not relicensed. Raster-specific terms continue to apply.
