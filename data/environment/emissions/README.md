# Greenhouse gas and PM2.5 emissions in India

The [Climate TRACE India files](https://data.humdata.org/dataset/ind-climate-trace) contain estimates for 2024, 2025 and January through September 2026. The last period is incomplete. All quantities are tonnes. PM2.5 here measures emissions at the source. Ambient concentrations from air quality monitors use different units.

## Files

- `emission-sources.gpkg` and `emission-sources.parquet` each contain one point per source ID. Year suffixes identify each reporting period. Several IDs can share coordinates.
- `point-emissions.csv` contains one row per source and year. Use `id` and `year` together. The 3,471 sources include manufacturing, mining, power and transport.
- `district-sector.csv` sums the 3,391 point sources with a unique Census 2011 district match. The point files retain 80 India-tagged records outside the mapped outline, including 77 shipping sources. Read `district_id` as text. A missing district and sector combination has no matched records.
- `area-estimates.csv` contains 2,028 separate series for road transport and fuel use in buildings. The centroid locates a reporting area. Do not map it as a facility or assign its emissions to the district containing the centroid.

`ch4_tonnes` is methane. `co2e_20yr_tonnes` uses a 20-year global warming potential. Adding methane to this figure would double count its contribution. `pm2_5_tonnes` is fine particulate matter. See the [source methods](https://climatetrace.org/data) for model assumptions.

## Sources and terms

Credit Climate TRACE and contributors, India source files distributed through HDX in November 2026. [CC BY 4.0 and exceptions](https://climatetrace.org/terms) apply. India Geodata combined the three series, separated area estimates and assigned point records to [DataMeet](https://github.com/datameet/maps) districts (CC BY 2.5 India) with the SOI outline (CC BY 4.0).

## Rebuild

Save the three HDX files ending in `_source.csv` in `source/`. Use Python 3.12 and `requirements-constituency-data.txt` from the repository root.

```sh
python scripts/build-trace-india.py source out
```

The script pins the source hashes, compares all source-year identifiers and locations across pollutants, checks reporting periods and reconciles matched totals by pollutant. The release checks also compared every GIS value and both observation tables to the original series.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-emission-sources/)
