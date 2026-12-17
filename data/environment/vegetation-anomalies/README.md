# Vegetation anomalies by Census district

[Copernicus GDO](https://data.jrc.ec.europa.eu/dataset/ea144baf-f8f4-4451-aefe-fc20edcc8cc7) compares the fraction of photosynthetically active radiation absorbed by vegetation (FAPAR) with the 2012–2020 baseline. A negative anomaly indicates less absorption than usual for that time of year. Drought is one possible cause.

The [India extract](https://data.humdata.org/dataset/ind-anomalies-fapar-viirs) contains 534 periods, from 21 January 2012 to 20 November 2026. Each month has three intervals, starting on days 1, 11 and 21. The last ends on the final day of the month. July 2026 marks the transition from Suomi NPP to NOAA-21 and from version 3.0.0 to 3.1.0. The periods starting 21 July and 1 August 2022 are marked provisional by the provider.

## Files and coverage

- `district-fapar.csv.gz` and `district-fapar.parquet` contain the same 341,760 rows. Join on the three-digit Census `district_id` and `start_date`. Keep leading zeros. The dates are inclusive.
- `raster-index.csv` identifies each source file, product version, provisional status and number of districts with data.
- `fapar-india-2012-2026.zip` contains 15 original annual ZIP files. Extract the desired year for GeoTIFFs, notices and version notes.

`mean_anomaly` is the arithmetic mean of valid standardised anomalies for grid cells whose centres fall inside a district. It is a unitless value. Each cell has equal weight. The grid spacing is 1/12 degree. The supplied rasters end at 33.25° N, leaving part of northern India outside the grid.

`grid_cells` counts centres in the source extent. `valid_cells` counts those with a usable value in that period. Blank means indicate no valid cells. Fourteen districts contain no grid centre and another ten have no valid values in any period. Of 341,760 district periods, 315,718 have a mean. Check cell counts before comparing dates.

## Attribution

© European Union, Joint Research Centre. Copernicus Global Drought Observatory, GDO FAPAR Anomaly (VIIRS), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). India Geodata computed district means using [DataMeet Census 2011 districts](https://github.com/datameet/maps/tree/master/Districts), CC BY 2.5 India. The source archives are unchanged.

## Rebuild

Place the 15 yearly archives in `source/`. With Python 3.12 and `requirements-constituency-data.txt`, run from the repository root.

```sh
python scripts/build-fapar-india.py source out
```

The builder checks archive integrity, grid alignment, dates, product versions and unique keys. Both tables were compared after reading them back. A separate point-in-polygon check reproduced the cell counts and means for every district on eight dates, including both provisional periods.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-vegetation-anomalies/)
