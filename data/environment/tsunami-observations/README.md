# Historical tsunami observations in India

[NOAA’s Global Historical Tsunami Database](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ngdc.mgg.hazards:G02151) links reports of water reaching a location to the event that caused it. We selected observations by NOAA’s country field. Events can originate outside India.

- `tsunami-observations.csv` retains all 387 reports. The GeoPackage and zipped GeoJSON contain the 376 observations with coordinates. They represent 331 distinct coordinate pairs.
- `tsunami-events.csv` contains 26 source events. Join on `tsunamiEventId`. Coordinates in this table describe the source event. The counts refer only to Indian observations.
- `noaa-source-pages.zip` preserves the two India observation pages and all 16 global event pages as received.

The 26 December 2004 tsunami accounts for 317 reports, including 315 with coordinates. Its source event is 2439, off Sumatra. Restricting the event search to India would miss those reports.

## Measurements and reliability

Water height is recorded for 288 observations and horizontal inundation distance for 226. Both are in metres. Blank fields mean the information is unavailable. Measurement methods vary. See [NOAA’s definitions](https://www.ncei.noaa.gov/products/natural-hazards/tsunamis-earthquakes-volcanoes/tsunamis/global-historical-data).

Retain `sourceEventValidity`, `doubtful` and `typeMeasurementId` when comparing reports. The archive includes uncertain and rejected accounts. For a narrower selection, `validity4_flag_n` marks records with event validity 4 and observation flag n. There are 344 geolocated records meeting both criteria. Historical observations cannot define current inundation zones.

Credit National Geophysical Data Center / World Data Service, NCEI/WDS Global Historical Tsunami Database, NOAA NCEI, [doi:10.7289/V5PN93H7](https://doi.org/10.7289/V5PN93H7), accessed 13 December 2026. India Geodata selected records and joined event IDs.

## Rebuild

Extract the source ZIP to `source/`. The original endpoints were [runups for India](https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/runups?country=INDIA&page=1) and [global events](https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events?page=1), paged through each result set. Use Python 3.12 and `requirements-constituency-data.txt`.

```sh
python scripts/build-tsunami-india.py source out
```

The script checks page counts, unique IDs, dates, validity codes, earthquake IDs, coordinate ranges and record counts. The two GIS files were reopened and checked against the observation IDs and coordinates in the CSV.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-tsunami-observations/)
