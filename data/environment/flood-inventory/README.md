# India Flood Inventory, 2014-2016

The [district layer](https://github.com/hydrosenselab/India-Flood-Inventory/tree/db1d8f8321e8dfaebc87369f77474a6e8d66f5fa/Shapefile_corrected) covers
290 IMD event IDs and 321 districts. Count distinct `FID` values to count events.
The polygons show the affected districts. They do not measure the area inundated.
Use this layer's dates and IDs together. Later inventory tables can assign a
different date or district list to the same ID.

## Contents

| File | Description | Size |
|---|---|---|
| [Checked GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/flood-inventory/INDIA_FLOOD_INVENTORY_V3.checked.geojson) | 1,005 distinct event and district pairs | 24.8 MiB |
| [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/flood-inventory/INDIA_FLOOD_INVENTORY_V3.geojson) | 1,006 records, including one duplicate | 28.6 MiB |

The [check script](../../../scripts/check-flood-inventory.py) removes the repeated
Etah record for `UEI-IMD-FL-2015-0100` and repairs the self-intersecting Cuddalore
rings for `UEI-IMD-FL-2015-0092` and `UEI-IMD-FL-2015-0093`. The district bounds,
attributes and event count are unchanged. To rebuild with Python and Shapely 2,
run this from the repository root after downloading the original.

```bash
python scripts/check-flood-inventory.py INDIA_FLOOD_INVENTORY_V3.geojson INDIA_FLOOD_INVENTORY_V3.checked.geojson
```

## Attributes

- **StartDate / EndDate** -- Flood event date range
- **State** -- Affected state(s)
- **Districts** -- Affected district(s)
- **MainCause** -- Primary cause (monsoon, cyclone, dam release, etc.)
- **EventSour** -- Source of event report

## Source

- **Repository:** [HydroSense Lab, IIT Delhi](https://github.com/hydrosenselab/India-Flood-Inventory). The corrected Shapefile credits Girish Patidar.
- **Zenodo (latest):** <https://zenodo.org/doi/10.5281/zenodo.4742142>

## Citation

Saharia, M., Jain, A., Baishya, R.R. et al. India flood inventory: creation
of a multi-source national geospatial database to facilitate comprehensive
flood research. *Nat Hazards* 108, 619–633 (2021).
<https://doi.org/10.1007/s11069-021-04698-6>

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-flood-inventory/)
