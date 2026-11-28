# Election results and votes

Five download collections complement the existing constituency boundaries:

| Collection | Coverage | Geography | Reuse |
| --- | --- | --- | --- |
| [in-rolls](in-rolls/) | Recent general, assembly, by-election and adjourned polls | Constituency tables | ECI/TCPD source terms; TCPD-derived fields are non-commercial |
| [ECI / OGD](eci/) | 2024 Lok Sabha detailed results and a derived winners extract | 542 reported constituencies; excludes Surat | GODL-India; preserve source disclaimer |
| [TCPD](tcpd/) | Historical parliamentary and assembly candidate results, June 2023 archive | Constituency tables with election identifiers | TCPD non-commercial terms |
| [SAGE](sage/) | 2019 polling-station votes, Dataverse V5 | Partial coordinates and separate WKB geometries | CC0-1.0 |
| [Bhavnani](bhavnani/) | National 1977–2014 and state 1977–2015, Dataverse V4 | Historical constituency tables | CC0-1.0 |

Use **Electoral Data → Results & votes** on the [website](https://yashveeeeeeer.github.io/india-geodata/electoral/results/). These are downloads, not Map Maker layers or a Projects dashboard. No geocoding or constituency join is silently applied.

Each folder contains a README, source notes, reuse terms, metadata, a file manifest and SHA-256 checksums. Fourteen files are hosted in five dated GitHub Releases. Byte hashes were computed from the downloaded files on 2026-11-28. Source tables are unchanged; the separate ECI winners extract is labelled as a derivative. Shortened Bhavnani and SAGE filenames are recorded alongside their original names.

## Reproduce the checks

Download each release's assets to `.cache/electoral-results/<collection>/`, where the collection folder names match this directory. Then run:

```sh
python scripts/electoral_results.py verify --assets-dir .cache/electoral-results
python scripts/electoral_results.py winners .cache/electoral-results/eci/33-Constituency-Wise-Detailed-Result.csv .cache/electoral-results/eci/eci-lok-sabha-2024-winners-542.csv
python scripts/validate-metadata.py
python scripts/generate-catalog.py
node --test tests/electoral-results.test.js
python -m unittest discover -s tests -p test_electoral_results.py
```

The ECI extract excludes NOTA, fails on tied leaders, and selects the highest candidate vote count for each state/constituency. Margins compare the top two candidates. It contains 542 winners and does not supplement Surat. The original CSV includes 8,901 candidate/NOTA records and eight footer/blank records. Its upstream archive did not record the original ECI download URL; see the full provenance in the ECI folder.

SAGE’s return file has 14,730,288 rows. Deduplicating `NAME1`, `NAME2`, `NAME3`, `NAME3_b`, `NAME3_c` and `year` gives 1,020,235 stations, of which 658,615 have latitude/longitude. The geometry file contains 1,020,235 rows and declares EPSG:3857 in its embedded GeoParquet metadata. Latitude/longitude use WGS84. Null location keys must be handled explicitly when joining.

## Updates

Pin source repository revisions or Dataverse versions; inspect source terms; download and independently hash the files; update coverage and counts; create a new dated release; verify its asset sizes and digests before updating metadata. Run the catalog generator to refresh both the homepage and results index. Never replace an existing snapshot silently.
