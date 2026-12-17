# Historical Built-up Surface (GHSL)

[GHS-BUILT-S R2023A](https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php) estimates the surface occupied by buildings in each 100 m cell. These estimates use satellite observations and modelling across time. The district boundaries are fixed at the 2011 Census geography to make years comparable.

The table has one row per district and year. Read `district_id` as three digits. `built_m2` and `built_km2` give the same area in square metres and square kilometres. The map has a separate field for each year.

The calculation uses cell centres in [Census districts](https://github.com/datameet/maps/tree/master/Districts) clipped to the [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country). The grid uses World Mollweide (ESRI:54009). Values range from 0 to 10,000 m² per cell. NoData (65,535) and cells outside cropped tiles are excluded. Lakshadweep has 66,672 valid cells out of 66,686 in each year.

© European Union. Pesaresi, M. and Politis, P. (2023), [GHS-BUILT-S R2023A](https://doi.org/10.2905/9F06F36F-4B11-47EC-ABB0-4F8B7B1D72EA), European Commission Joint Research Centre. India Geodata calculated district sums. DataMeet Maps, 2011 Census districts (CC BY 2.5 India) and India SOI outline (CC BY 4.0).

## Rebuild

Download the 65 ZIP files listed in `source-tiles.csv` into `source/`. Keep the upstream filenames and verify the SHA-256 values. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-built-up-surface.py source out
```

All five epochs have valid cells in 640 districts. A separate extraction for Pune matched the valid cell counts and built-up area in all five years.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-built-up-surface/)
