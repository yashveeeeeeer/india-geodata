# Road Surfaces (HeiGIT)

[HeiGIT](https://data.humdata.org/dataset/india-road-surface-data) combines OpenStreetMap surface tags with predictions from Mapillary street imagery. The [full GeoPackage](https://downloads.ohsome.org/hdx/mapillary_road_surface/heigit_ind_roadsurface_lines.gpkg) contains 13,227,509 features. Both coverage tables include the 11,978,894 rows with no classification. Unknown surfaces must stay separate from unpaved roads.

The GeoParquet contains the 1,248,615 classified features. `class_osm_first` takes `osm_surface_class` when available and otherwise uses `pred_class`. Both inputs and both provider combinations are retained. Of the 2,944 rows where the inputs disagree, 71 have a provider OSM-priority value that differs from this rule. The tables count these under `source_differences`.

`rows` counts features. `with_length` counts rows with a reported length. `length_m` sums those lengths in metres. A total of 167,746 rows lack length. Some roads cross borders. The source geometry is preserved. The CSV tables distinguish the evidence used for classification from road type.

HeiGIT, © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). India Geodata selected classified features and calculated the summary tables.

## Rebuild

Download `heigit_ind_roadsurface_lines.gpkg` using the full GeoPackage link above. Put it in `source/`. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-road-surfaces.py source out
```

The source passed SQLite integrity checks. All 13,227,509 rows reconcile to the coverage tables. All exported lines are valid and have a class.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infra-road-surfaces/)
