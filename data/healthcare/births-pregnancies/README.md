# Births and Pregnancies (WorldPop)

WorldPop’s [live births](https://data.humdata.org/dataset/worldpop-births-for-india) and [pregnancies](https://data.humdata.org/dataset/worldpop-pregnancies-for-india) grids estimate counts for 2015. April 2018 is the production date of version 2. Each archive contains a 1 km GeoTIFF and the source notes.

The birth estimates use UN national totals. The pregnancy estimates use national totals from the Guttmacher Institute and account for outcomes including miscarriages and stillbirths. Their difference cannot be interpreted as a count of any single outcome.

District values sum valid cells whose centres fall inside each [Census 2011 district](https://github.com/datameet/maps/tree/master/Districts). `births_cells` and `pregnancies_cells` give sample counts. Estimates retain three decimals. Read `district_id` as three digits. For national estimates use the original grids, since grid and district boundaries differ.

WorldPop, University of Southampton (2018). [India 1km Births, version 2](https://data.worldpop.org/GIS/Births/Individual_countries/IND/India_1km_Births.7z), DOI 10.5258/SOTON/WP00554. [India 1km Pregnancies, version 2](https://data.worldpop.org/GIS/Pregnancies/Individual_countries/IND/India_1km_Pregnancies.7z), DOI 10.5258/SOTON/WP00605. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). DataMeet Maps, CC BY 2.5 India.

## Rebuild

Put the two original `.7z` archives in `source/`. The script uses bsdtar, available as `tar` on Windows. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-births-pregnancies.py source out
```

The source notes and grid names agree on 2015. Both grids have identical transforms and valid values in all 640 districts. The minimum sample is 13 cells.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/health-births-pregnancies/)
