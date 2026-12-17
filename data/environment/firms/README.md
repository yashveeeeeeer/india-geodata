# Active fires and thermal anomalies in India

These are detections of heat by the VIIRS instrument. Consecutive observations and multiple satellite passes can record the same source. Industrial activity can also produce a detection. Counts cannot establish the number of fires or area burned.

## Suomi NPP archive

- `viirs-snpp-2012-2025.zip` contains 14 annual GeoParquet files with 8,198,335 points in the India outline. The first observations are from 20 January 2012.
- `district-month.csv` groups detections by month, 2011 Census district and source type. The source codes distinguish presumed vegetation fires (0), active volcanoes (1), other fixed land sources (2) and detections over water (3). See the [NASA VIIRS guide](https://ladsweb.modaps.eosdis.nasa.gov/archive/Document%20Archive/Science%20Data%20Product%20Documentation/VIIRS_C2_AF-375m_User_Guide_1.2.pdf#page=9) for classification limits.
- `archive-coverage.csv` records the input and retained counts for each year. Of 8,223,393 records in NASA's India files, 25,058 fell outside the selected outline. Of the retained points, 10,592 have no unique district match.

## NOAA-20 and NOAA-21, 6–12 December 2026

The CSV and GeoPackage contain the same 20,178 observations, including 10,505 from NOAA-20 and 9,673 from NOAA-21. Two have no unique district match. The daily table groups detections by UTC date, satellite and district. This is a dated extract of the near-real-time feed. Get the latest [24-hour, 48-hour and seven-day files from NASA](https://firms.modaps.eosdis.nasa.gov/active_fire/).

The two satellites have different overpass times. Adding these counts to the single-satellite archive would change the sampling frequency. The near-real-time feed also lacks the archive's source type field.

## Fields and reuse

Read `district_id` as three-digit text. Blank IDs keep unmatched observations in the totals. Only observed combinations are listed. A missing row does not establish that there were no fires.

`acquired_utc` combines the original date and time. `source_row` starts at one after the header of each source CSV. We expanded confidence codes to low, nominal and high. `frp` is fire radiative power in megawatts. Seven negative source measurements have `negative_frp` set and a blank power value. The corresponding detections remain in the counts.

We acknowledge the use of data from NASA's Fire Information for Resource Management System (FIRMS), part of NASA's Earth Observing System Data and Information System. Sources include the [country archive](https://firms.modaps.eosdis.nasa.gov/country/) and [South Asia VIIRS feeds](https://data.humdata.org/dataset/nasa-firms-active-fire-south-asia-viirs), accessed 13 December 2026. India Geodata filtered points to the [DataMeet](https://github.com/datameet/maps) SOI outline (CC BY 4.0) and assigned Census 2011 districts (CC BY 2.5 India).

## Rebuild

Extract `firms-source-csv.zip` to `source/`. It preserves all 14 NASA country files and both original South Asia feeds. Use Python 3.12 and `requirements-constituency-data.txt` from the repository root.

```sh
python scripts/build-firms-india.py source work out
```

The builder validates years, satellites, timestamps, confidence classes and coordinates. It counts only unique polygon matches as assigned. We checked the archive members against the source bytes, reconciled all monthly groups against the annual points and verified district assignments for the December extract and a sample from every year.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-firms/)
