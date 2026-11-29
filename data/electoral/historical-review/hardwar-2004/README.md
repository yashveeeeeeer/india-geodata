# Hardwar: 2004 PC reference

One approximate research footprint, reusing the unchanged SHRUG Census 2011 district polygon. The official 2004 PC contains the whole district. This is later research geometry with kilometre-scale uncertainty, not a certified historical boundary or a seamless national partition.

[Boundaries and matching nightlights](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-hardwar-2026-11) are available as GeoJSON/GeoParquet and CSV/Parquet. Select **2004 reference -- Hardwar research (1 PC)** on the [boundary page](https://yashveeeeeeer.github.io/india-geodata/electoral/#historical-pc-hardwar-2004) or [nightlights page](https://yashveeeeeeer.github.io/india-geodata/nightlights/).

## Identity and verification

The [ECI 2002 district list](https://cdnbbsr.s3waas.gov.in/s3cbf8710b43df3f2c1553e649403426df/uploads/2025/05/20250513801229772.pdf), pages 1-2, assigns ACs 19-27 to Hardwar. The 2004 election report assigns these nine whole ACs to PC 5. The [Census 2011 handbook](https://censusindia.gov.in/nada/index.php/catalog/1315/download/4274/DH_2011_0513_PART_B_DCHB_HARDWAR.pdf), physical page 17, records no district jurisdiction change during 2001-2011. [Membership](membership.csv) and [provenance](provenance.json) retain the source pages and hashes.

The polygon is copied without shifting, tracing, clipping or smoothing. Separate checks confirm the source identifiers, exact coordinate preservation, valid geometry and equality between GeoJSON and GeoParquet. Comparison with a separate SOI district polygon gives 0.940 intersection-over-union and 0.871 km centroid separation. The official Census map is registered using six PMGSY village locations, with eleven held-out locations giving 1.824 km RMSE and 3.746 km maximum error. Map-to-polygon boundary distances have a 2.66 km 95th percentile.

These are broad placement checks. Village symbols are approximate, and maps can share source lineage. The polygon covers 2,276.94 sq km, compared with the official tabulated 2,360.20 sq km; river coverage and generalized research geometry differ. No claim of sub-kilometre accuracy or exact historical river boundaries is made. See [geometry checks](geometry-verification.json) and [map controls](hardwar-map-controls.csv).

## Nightlights and code

The same fixed footprint is used for every year. Native DMSP covers 1992-2013, retaining 34 satellite-year records. Native VIIRS covers 2012-2025; 2012 is April-December. The harmonized file keeps Li DMSP-like 1992-2024 and Chen VIIRS-like 1992-2025 in separate columns. VIIRS 2026 supplies January-October monthly data and an observation-weighted partial-year composite. Nightlights dates do not extend the verified election framework backwards or forwards.

All 115 annual and 11 monthly/composite polygon-raster comparisons passed separate pixel checks. Existing verified raster crops were reused; previous boundaries and panels were not rebuilt. SHRUG state and district identifiers are retained in every panel. See [verification.json](verification.json).

Code: [build](../../../../scripts/build-hardwar-historical-pc.py), [independent geometry checks](../../../../scripts/verify-hardwar-historical-pc.py), [annual extraction](../../../../scripts/build-historical-nightlights.py), [monthly extraction](../../../../scripts/build-viirs-partial-year.py) and [packaging](../../../../scripts/package-hardwar-historical-nightlights.py). The input subsets and source hashes are in this folder. Download the three source PDFs named in `provenance.json` for the identity and map check.

```sh
python scripts/build-hardwar-historical-pc.py --existing-registry EXISTING_GEOMETRY/editions.json --output BUILD
python scripts/verify-hardwar-historical-pc.py --build BUILD --census-pdf CENSUS_PDF --district-list-pdf ECI_2002_PDF --election-report-pdf ECI_2004_PDF
python scripts/build-historical-nightlights.py --geometry BUILD/geometry --cache CACHE --original-build ORIGINAL_BUILD --verified-build VERIFIED_BUILD --output BUILD
python scripts/build-viirs-partial-year.py --geometry BUILD/monthly-geometry --monthly VERIFIED_MONTHLY --output BUILD/monthly-panels
python scripts/package-hardwar-historical-nightlights.py --build BUILD --output RELEASE --release-url RELEASE_URL
```

The derivative is CC BY-NC-SA 4.0. Credit Development Data Lab SHRUG and Census of India; retain their identifiers. PMGSY and Survey of India are comparison references with their own attribution. Raster-specific terms continue to apply.
