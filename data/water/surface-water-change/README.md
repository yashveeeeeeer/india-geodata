# Surface Water Occurrence and Change (JRC)

[Global Surface Water v1.5](https://global-surface-water.appspot.com/download) summarises Landsat observations from 1984 to 2024. The 11 GeoTIFFs retain the native 0.00025° grid, about 30 metres at the equator.

- Band 1 is water occurrence, the percentage of valid observations classified as water. Zero means no observed water. The district distribution reports square kilometres for each percentage from 0 to 100.
- Band 2 is the transition class. Codes 0–3 represent non-water, permanent, new permanent and lost permanent water. Codes 4–6 represent seasonal, new seasonal and lost seasonal water. Codes 7 and 8 identify changes from seasonal to permanent and the reverse. Codes 9 and 10 identify ephemeral permanent and ephemeral seasonal water.
- Both bands use 255 for NoData. Check valid area separately for each band. The 90–100% occurrence field uses band 1 and can differ from the permanent class in band 2.

The district CSV and GeoPackage use [2011 Census districts](https://github.com/datameet/maps/tree/master/Districts). Read `district_id` as three digits. Each cell centre within the country outline is assigned to one district where possible. The higher code takes precedence in overlaps. Cell areas account for latitude on the WGS84 ellipsoid.

Source: EC JRC/Google. [Pekel et al., Nature (2016)](https://doi.org/10.1038/nature20584). India Geodata clipped and paired the two bands and calculated district areas. DataMeet Maps, 2011 Census districts (CC BY 2.5 India) and India SOI outline (CC BY 4.0).

## Rebuild

Download the 22 rasters in `source-tiles.csv` to `source/` using the original filenames. Verify the checksums. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-surface-water-change.py source out
```

Both layers contained valid samples in all 640 districts. The build checks the two grids for alignment, allowed values, band order and NoData encoding.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-surface-change/)
