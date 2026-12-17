# Internal Displacement Updates (IDMC)

The [Internal Displacement Monitoring Centre](https://data.humdata.org/dataset/ind-idmc-idu-events) records movements associated with disasters and conflict. These provisional reports cover 2 January 2025 to 5 November 2026.

Use `event_id` to join the event index to reports. The index gives the earliest and latest reported displacement dates and counts of reports in each role. The source `id` identifies a single report. Of 546 events, 520 have at least one recommended figure.

`recommended.csv` retains IDMC’s recommended figures. `triangulation.csv` contains supporting reports that can describe the same movements. Adding the files together would double count some movements. Even within an event, check locations, periods and qualifiers before summing figures.

For 711 reports the location accuracy is a single state or equivalent region. The supplied coordinates often represent a region or group of places. Use the location fields to interpret them.

IDMC via HDX, [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). India Geodata indexed and split the reports. The original CSV is included.

## Rebuild

Put `ind_idmc_idu_events.csv` in `source/`. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-displacement-updates.py source out
```

The two reporting roles account for all 948 unique report IDs. The event index preserves 546 event IDs and separates report counts from displacement figures.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/population-displacement/)
