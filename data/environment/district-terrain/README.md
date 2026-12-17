# District Elevation and Slope (SRTM)

[NASA’s Shuttle Radar Topography Mission](https://portal.opentopography.org/datasetMetadata?otCollectionID=OT.042013.4326.1) measured elevations in February 2000. The district table uses the one arc-second SRTM GL1 grid and [Census 2011 districts](https://github.com/datameet/maps/tree/master/Districts) clipped to the [India SOI outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country). Keep leading zeros in the three-digit `district_id`.

- `elevation_p05_m`, `elevation_p50_m` and `elevation_p95_m` give the 5th, 50th and 95th percentiles in metres above the EGM96 geoid.
- `slope_p50_deg` is the median local slope in degrees. The Horn calculation uses a complete 3 × 3 neighbourhood and WGS84 distances at each latitude. Slopes are rounded to 0.01°.
- `posts` counts grid points inside the district. `elevation_posts` and `slope_posts` count usable samples. Each post has equal weight. Percentiles use the nearest rank.

The [tile index](https://opentopography.s3.sdsc.edu/raster/SRTM_GL1/SRTM_GL1_srtm.vrt) contains 391 of the 394 cells intersecting the outline. N11E071, N11E074 and N12E071 are absent. Lakshadweep has elevations at 362,497 of 711,073 grid points. This fraction measures grid coverage within the boundary, including water. Missing values are excluded. Shared edges are counted once, using the north and west edges of each tile.

NASA JPL, SRTMGL1 v003, NASA LP DAAC via OpenTopography ([reuse guidance](https://forum.earthdata.nasa.gov/viewtopic.php?t=6891)). DataMeet Maps supplied the district boundaries ([CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/)) and country outline ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Rebuild

Download each available tile listed in `srtm-tiles.csv` into `source/` as `<tile>.tif`. Check the SHA-256 values. Run from the repository root with `requirements-constituency-data.txt` installed.

```sh
python scripts/build-district-terrain.py source out --workers 3
```

All 391 raster checksums matched the inventory. A separate calculation on ten districts reproduced their sample counts, three elevation percentiles and median slopes.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-district-terrain/)
