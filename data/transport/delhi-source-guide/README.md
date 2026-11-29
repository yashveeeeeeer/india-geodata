# Delhi bus and metro GIS

[Choose and download GIS files](https://yashveeeeeeer.github.io/india-geodata/projects/delhi-transit/). Acquired 29 November 2026 from Delhi Transport Stack's public OTD endpoints. The old directory and source-register URLs are retained.

| Feed | Stops | Route IDs | Supplied shapes | Trips | Calendar in source |
| --- | ---: | ---: | ---: | ---: | --- |
| DTC / DIMTS bus, v32 | 6,862 | 2,574 | 3,498 | 80,357 | 2025-01-01 to 2040-01-01 |
| DMRC metro | 262 | 36 | 36 | 5,438 | 2019-01-01 to 2025-12-31 |

These are downloaded snapshots. A calendar is not a historical panel, proof of operating frequency, or a guarantee of service through its end date. The metro feed does not establish the complete 2026 network. Bus coverage includes services outside Delhi, including Karnal and Rewari. Both original OTD form endpoints returned HTTP 504; these are the Transport Stack editions, not copies of an unreceived older download.

## Files

Each network has a GeoPackage with `stops`, `shapes` and `routes`, separate GeoJSON files for each layer, a route table and a route-to-shape CSV. Every original GTFS ZIP is mirrored byte-for-byte, preserving all schedules and other source tables. IDs remain strings. Coordinates are WGS84, EPSG:4326.

- `stops`: source stop coordinates and attributes.
- `shapes`: one row per source shape, ordered by numeric `shape_pt_sequence` without snapping, simplification or interpolation.
- `routes`: one row per route/shape pair, joined to source route attributes; `trip_count` is the number of scheduled trips referencing that pair across all service IDs, not daily service or passenger counts.
- `geometry_status=single_point_source_shape`: two bus shapes, `shp_3_2561` and `shp_3_2626`, have one distinct coordinate and cannot form a line. The records retain null geometry. Their route IDs, `3565` and `3738`, also have usable shapes; no route identity is dropped.

These files contain points and lines, not polygon boundaries or service-area estimates. Supplied route shapes are not certified road or track surveys.

## Verification

The independent verifier rereads GTFS with Python's CSV reader. It checks every stop and shape vertex against GeoJSON and reopened GeoPackage layers; complete ID sets and joins; original ZIP hashes; geometry validity; SQLite integrity; service references; stop sequences; and times including hours above 24. It also measures unique stop/shape pair distances in EPSG:32643. No missing foreign keys, duplicate primary IDs, invalid time strings, or backwards times were found.

81 bus and 26 metro stop/shape pairs exceed 100 m; none exceed 500 m (maximum 131.78 m and 188.69 m respectively). Coordinates are retained, not silently corrected. Bus `feed_info.txt` contains two publisher rows; a full GTFS validator certification is not claimed. Four named-place comparisons against OpenStreetMap are 28.87-96.76 m from the source stop locations; those are spot checks, not a survey of every feature. See [verification.json](verification.json) and [source-receipts.json](source-receipts.json).

## Reproduce

Install Python 3.12 with `geopandas`, `pandas`, `pyogrio`, `shapely` and `pyproj`. Download `delhi_buses_static_gtfs_v1.zip` and `dmrc_static_gtfs_v1.zip` from the release or the exact source URLs in `source-receipts.json` into `input/`.

```sh
python scripts/build-delhi-transit-gis.py --source-dir input --output-dir output
python scripts/verify-delhi-transit-gis.py --source-dir input --output-dir output --report output/verification.json
python -m unittest discover -s tests -p test_delhi_transit.py
```

The verifier regenerates exhaustive source-to-export and timetable checks. The published report additionally records the four dated independent reference checks and source limitations. Binary GeoPackage hashes may change on rebuild because of container timestamps; IDs, coordinates and attributes must match.

## Attribution and terms

Source: **Delhi Transport Stack**, Delhi Transport Corporation, Delhi Integrated Multi-Modal Transit System Ltd., and Delhi Metro Rail Corporation. GIS editions are format conversions with route/shape joins and diagnostic flags; original archives are unchanged. Data are provided as-is without a guarantee of accuracy or fitness.

The [Transport Stack license](https://dts-backend.transportstack.in/api/document/download/5/02fde801-a396-4463-a7ba-3dab62638f68), Schedule 1, permits derivatives, use of parts and redistribution within collections, and requires attribution and identification of changes. It restricts redistribution of the licensed work on its own. These downloads are part of India Geodata's collection of works from multiple sources. Retain the source terms and notices when reusing them. The license PDF is included in the release. This is not CC BY licensing of the feeds.

## Surveys and ridership

The existing `sources.csv` and `sources.json` still document five sources. Their authored register is CC BY 4.0; linked report content retains its publisher's terms. NCRPB's historical survey report is not respondent microdata. Economic Survey and SDG tables report system-level daily average ridership, with different definitions and partial periods. These GIS files do not add ridership, ticket transactions or household travel diaries.
