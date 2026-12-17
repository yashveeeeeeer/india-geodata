# Ferry Terminals and Port Facilities (OSM)

The [HOT India Sea Ports extract](https://data.humdata.org/dataset/hotosm_ind_sea_ports) includes 681 features tagged `amenity=ferry_terminal`. Of these, 625 are points and 56 are polygons. The other 91 features retain their original port, harbour and land-use tags. For ferry routes, see [Inland Waterways](https://yashveeeeeeer.github.io/india-geodata/#infra-inland-waterways).

`meets_outline` records whether the geometry intersects the [DataMeet India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country). The source uses a different boundary. The extract retains 52 ferry features and 11 other features outside the project outline. Check these against local shorelines before assigning a district. A feature count can include more than one object at a single facility.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The original and derived databases are available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). India Geodata separated features by tag and added the outline flag using DataMeet Maps (CC BY 4.0).

## Rebuild

Place `hotosm_ind_sea_ports_osm_gpkg.zip` in `source/` without extracting it. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-ferry-terminals.py source out
```

The two groups account for all 772 original features. Both GIS formats passed geometry and record-count checks.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infra-ferry-terminals/)
