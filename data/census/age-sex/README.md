# Population by Age and Sex (WorldPop)

[WorldPop](https://data.humdata.org/dataset/worldpop-age-and-gender-structures-2015-2030-ind) estimates for 2025 on [DataMeet’s 2011 Census boundaries](https://github.com/datameet/maps/tree/master/Districts). The figures are modelled population counts. Keep `district_id` as a three-digit Census code when joining tables.

- The district CSV and GeoPackage contain female, male and combined totals and four age groups (0–4, 5–14, 15–64 and 65+).
- The detailed CSV separates infants under one and ages 1–4, then uses five-year groups through 85–89. A blank `age_max` means 90 or older.
- `both_sexes` comes from WorldPop’s combined grids. Small differences from the sum of the two sex grids come from the published values. Estimates are rounded to three decimals after aggregation.

Each district includes valid 1 km grid cells whose centres fall inside its boundary. Of 3,169,651 valid cells, 8,315 fall outside these districts and seven intersect more than one district at their centres. Use the original grids for a national total.

WorldPop, University of Southampton, [India R2025A v1](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/IND/v1/1km_ua/constrained/), constrained, UN-adjusted, 2025 (CC BY). Districts from DataMeet Maps ([CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/)).

## Rebuild

Download the 60 GeoTIFFs listed in `worldpop-grids.csv` into `source/`. Keep the original filenames and check their SHA-256 values. Run from the repository root with the packages in `requirements-constituency-data.txt`.

```sh
python scripts/build-worldpop-age.py source out
```

An independent point-in-polygon check reproduced all 38,400 district, age and sex estimates to the published precision. The GeoPackage matches the district CSV.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/population-age-sex/)
