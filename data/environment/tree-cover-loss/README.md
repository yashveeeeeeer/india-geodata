# Annual Tree Cover Loss (Hansen)

[Global Forest Change v1.13](https://storage.googleapis.com/earthenginepartners-hansen/GFC-2025-v1.13/download.html) identifies the year of tree-cover loss from Landsat observations. Loss can reflect harvesting, fire or other disturbances. The data alone cannot establish permanent deforestation. Changes in detection methods can affect comparisons between years.

The baseline counts the full area of land pixels with at least 30% canopy in 2000. The 30% threshold is a choice for this release. `tree_cover_2000_ha` records that area. `loss_ha` counts the area of those pixels assigned to the specified year by the [loss-year band](https://developers.google.com/earth-engine/datasets/catalog/UMD_hansen_global_forest_change_2025_v1_13). `loss_pct` divides cumulative loss by baseline area. Regrowth is excluded.

Join on the three-digit `district_id` from the [2011 Census districts](https://github.com/datameet/maps/tree/master/Districts). Both source tiles covering Lakshadweep (587) contain no valid land pixels in the district. Its area and loss values are blank. Three other districts have valid land but no qualifying baseline area. Their loss percentages are undefined.

Grid cells are assigned by centre within the India outline. Higher district codes take precedence in overlaps. Hectares are calculated on the WGS84 ellipsoid at each latitude.

Hansen et al. (2013), [Science 342, 850–853](https://doi.org/10.1126/science.1244693), Global Forest Change v1.13, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). DataMeet Maps, 2011 Census districts (CC BY 2.5 India) and India SOI outline (CC BY 4.0).

## Rebuild

Download the 33 GeoTIFFs listed in `source-tiles.csv` into `source/` using their original names. Verify the SHA-256 values. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-tree-cover-loss.py source out
```

The annual table includes 25 years for each of 640 district codes. Cumulative loss stays within baseline area. Both original masks for Lakshadweep were checked separately.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-tree-cover-loss/)
