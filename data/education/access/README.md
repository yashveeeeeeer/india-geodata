# Road distance to schools

The [HeiGIT India tables](https://data.humdata.org/dataset/india-accessibility-indicators) report modelled access to schools at 5 km intervals from 5 to 50 km. They cover 722 districts. At 5 km, 654 have an estimate.

Use `school-access.csv` for total and school-age population counts and percentages. Use `school-district-shares.csv` for cumulative shares of the total population, one row per district. Missing estimates remain blank.

Join `shapeID` to [2021 geoBoundaries districts](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/IND/ADM2/geoBoundaries-IND-ADM2_simplified.geojson). The source data and these tables carry CC BY-SA terms. Credit HeiGIT, OpenStreetMap contributors and WorldPop.

[Shared methods, attribution and build instructions](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/healthcare/access)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/education-access/)
