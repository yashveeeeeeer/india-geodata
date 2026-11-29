# Reproduce the approximation

Code is in the [repository scripts](https://github.com/yashveeeeeeer/india-geodata/tree/main/scripts). Extract `boundary-inputs.zip` into `inputs` and run:

```text
python scripts/build-western-pc-approximation.py --districts inputs/shrug-district-pc11.parquet --original-pc inputs/original-pc.parquet --villages inputs/shrug-rudraprayag-villages.parquet --crosswalk inputs/rudraprayag-all-origin-crosswalk.csv --urban inputs/shrug-dehradun-villages.parquet --bah-bazar inputs/bahbazar-2011-source-footprint.parquet --output rebuilt
python scripts/verify-western-pc-approximation.py --inputs inputs --geometry rebuilt/western-pc-approximated.parquet --build-report rebuilt/build-report.json --output geometry-checks.json
```

`metadata.json` pins the unprepared boundary. `prepare-research-nightlights.py` adds the standard identity fields. Annual and monthly panels use `build-historical-nightlights.py` and `build-viirs-partial-year.py`, followed by `verify-research-nightlights.py` against the same prepared geometry. Source raster versions, years and hashes are in `sources.json` and the verification reports. Existing annual crops and 2026 monthly files are reused. Python dependencies are in `requirements-constituency-data.txt`.

`verified_election_year=2004` refers to the seat identity roster. `exact_historical_extent_verified=false` and `approximated=true` describe the geometry. GeoJSON and GeoParquet retain identical geographic coordinates. Projected diagnostic copies can self-touch; exact geographic identity establishes zero export change without repairing the published polygon.
