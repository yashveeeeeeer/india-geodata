# Access to hospitals, primary care and schools

[HeiGIT](https://data.humdata.org/dataset/india-accessibility-indicators) estimated how many people could reach services using the OpenStreetMap road network and WorldPop population grids. Travel times assume driving at standard speeds. Unmapped facilities and roads can reduce the estimates.

| File | Districts | Measure |
|---|---:|---|
| hospital-access.csv | 712 | Driving time, 10 to 120 minutes |
| primary-access.csv | 249 | Driving time, 10 to 120 minutes |
| school-access.csv | 722 | Road distance, 5 to 50 km |

The two district share tables have one row per district and one column per threshold. The health table covers 714 distinct districts with at least one reported service. Shares are percentages of the total population. In the detailed files, columns with a population group prefix refer to that group. Columns containing `interval` measure the additional population in a band. Other values are cumulative. Do not add cumulative percentages.

A blank cell or absent row means no estimate was supplied. For example, 551 districts have hospital estimates at 30 minutes and 654 have school estimates at 5 km. Only 520 have both.

Join `shapeID` as text to the [2021 geoBoundaries district layer](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/IND/ADM2/geoBoundaries-IND-ADM2_simplified.geojson). All published names and IDs matched. District names can repeat. These codes differ from Census 2011 district codes.

Credit the Heidelberg Institute for Geoinformation Technology (HeiGIT), India Accessibility Indicators, February 2026, via HDX. The district extracts and summaries retain [CC BY-SA terms](https://data.humdata.org/dataset/india-accessibility-indicators). Source inputs include OpenStreetMap contributors and WorldPop. The separately linked geoBoundaries geometry has its own ODbL terms.

## Rebuild

Save the three `IND_*_access_wide.csv` files from HDX in `source/`. Save the linked district GeoJSON there as `ind-districts.geojson`. With Python 3.12 and `requirements-constituency-data.txt`, run from the repository root.

```sh
python scripts/build-service-access.py source out
```

Only ADM2 rows are used. The source national rows carry an inconsistent geographic label. The script checks names, keys, threshold sets, cumulative shares and totals, then converts metres to kilometres and seconds to minutes. The published files exclude boundary geometry. See the release manifest for input and output hashes.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/healthcare-access/)
