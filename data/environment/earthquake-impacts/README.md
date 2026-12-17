# Significant earthquakes and reported impacts

The [NOAA archive](https://doi.org/10.7289/V5TD9V7K) selects events by damage, deaths, magnitude, intensity or tsunami generation. Use it for historical impact research. Use [USGS epicentres](https://yashveeeeeeer.github.io/india-geodata/earth-science/#env-earthquakes) for a broader instrument-based series.

## Coverage and interpretation

The [HazEL India query](https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/earthquakes?country=INDIA) returned 102 events from 326 BCE to 2024. NOAA records the earliest event, in Kutch, as year `-326` (ID 9652). The original response is included in lossless gzip form. The CSV preserves all event IDs and source fields. Of 100 mapped locations, 87 fall inside the DataMeet SOI outline, including 19 before 1900. The other 13 may be offshore or across a border. Two records without coordinates remain in the table.

- Filter `scope` for inside, outside or missing coordinates. Dates with missing components retain those gaps.
- NOAA's `*AmountOrder` fields are severity bands. Keep event counts separate from `*Total` fields that can include associated hazards. Impacts can span countries. Missing values are unknown.
- A single USGS event within 60 seconds and 50 km gives a candidate link. The time difference is absolute and distance uses the WGS84 ellipsoid. If seconds are missing, comparison starts at the recorded minute.
- Among the 68 in-outline events from 1900 onward, 63 have one candidate and five have none. Review `candidate_usgs_id`, `distance_km` and `delta_s` before linking. Preserve conflicting measurements and avoid counting the same earthquake twice.

## Sources and reuse

National Geophysical Data Center / World Data Service, NCEI/WDS Global Significant Earthquake Database, NOAA NCEI, DOI 10.7289/V5TD9V7K, accessed 13 December 2026. [NOAA data policy](https://www.noaa.gov/office-education/outreach-communication/faq). [USGS ComCat](https://earthquake.usgs.gov/data/comcat/) and contributing networks, India snapshot of 29 November 2026. [DataMeet Maps](https://github.com/datameet/maps), outline under CC BY 4.0. India Geodata added spatial and time comparisons.

## Rebuild

Install `requirements-constituency-data.txt`. Decompress the source JSON. Keep the [USGS CSV](https://github.com/yashveeeeeeer/india-geodata/releases/download/earth-science-2026-11-29/usgs-india-earthquakes-2026-11-29.csv.gz) compressed. Run from the repository root.

```sh
python scripts/build-significant-quakes.py hazel-india.json usgs-india-earthquakes-2026-11-29.csv.gz output
```

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-earthquake-impacts/)
