# Annual building estimates for India

[Explore district trends and select a GeoTIFF](https://yashveeeeeeer.github.io/india-geodata/building-change/) · [WorldPop India grids](https://data.worldpop.org/repo/prj/Google_OBT_v2_5/v1/T_0_4/IND/)

## Choosing a table

Each CSV contains one record per region and year. Join to the corresponding fixed edition of the [nightlights panels](https://yashveeeeeeer.github.io/india-geodata/nightlights/) using `region_id` and `year`. The same polygons are used in every year. The three geographic levels overlap. Do not sum across them.

| File | Boundaries | Rows | Terms for the boundary contribution |
|---|---|---:|---|
| [District](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-building-change-2016-2023/buildings-district-2016-2023.csv) | 640 Census 2011 districts | 5,120 | DataMeet CC BY 2.5 India |
| [Parliamentary](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-building-change-2016-2023/buildings-pc-2016-2023.csv) | 543 DataMeet 2019 PCs, full geometry | 4,344 | CC BY-SA 2.5 India |
| [Assembly](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-building-change-2016-2023/buildings-ac-2016-2023.csv) | 4,076 Susewind 2014 seats including Sangha | 32,608 | CC BY-NC-SA 4.0, non-commercial only |

## How to read the figures

These are model estimates from WorldPop's 100 m grids derived from Google Open Buildings 2.5D Temporal, version 1.0, threshold 0.4. They cover rural and urban areas. Differences between years may reflect imagery, detection and height errors. Do not interpret changes as verified construction or demolition.

- `count` sums the gridded count estimates. `surface_m2` is estimated footprint area in square metres. `volume_m3` is estimated building volume in cubic metres. Each raw volume unit represents **10 m³** according to [Table 1 of the methods paper](https://gatesopenresearch.org/articles/10-33) and [the authors' code](https://github.com/rhorom/ob_25d/blob/e558a2105c086dd4c046f94c725deaa960f9c657/openBuildings_download.py). The tables already include this conversion. Do not multiply them again.
- `source-rasters.csv` links all 24 original GeoTIFFs. The multiplier converts valid grid values to the unit of the named panel field. Exclude NoData first. Raw count uses 8888, and area and volume use -99999.
- `grid_cells` counts cells with centres inside the polygon and source extent. Each field ending in `_cells` counts non-NoData cells for that metric. Many unbuilt areas have no recorded value. These counts do not measure geographic completeness. A blank estimate means no contributing cells.
- `computed` means each metric has at least one contributing cell. Of the Assembly rows, 22 have `no_coverage`, five have `partial_metrics` with no count, and eight have `excluded_nonterritorial_sangha`. All other rows have three estimates. Check the source geometry before using small seats, particularly Bahour and Waraseoni. Boundary gaps and overlaps affect totals.

## Credits and terms

Credit Rhorom Priyatikanto, Heather Chamberlain, Maksym Bondarenko, Wen-Bin Zhang, Natalia Tejedor-Garavito and Andrew J. Tatem, [WorldPop, University of Southampton, v1.0](https://doi.org/10.5258/SOTON/WP00850), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source imagery and estimates come from [Google Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal). Contains modified Copernicus Sentinel data 2016–2023. India Geodata aggregated country rasters to fixed polygons and converted volume units.

Retain the applicable boundary credits and terms alongside the WorldPop attribution. Credit [DataMeet districts](https://github.com/datameet/maps/tree/master/Districts) under [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/), [DataMeet Parliamentary geometry](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/electoral/parliamentary-constituencies/national) under [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/) and [Raphael Susewind](https://doi.org/10.4119/unibi/2674065) under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The Assembly file retains non-commercial and share-alike restrictions.

## Rebuild

Use Python 3.12 with `requirements-constituency-data.txt`. Save the original files listed in [source-rasters.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-building-change-2016-2023/source-rasters.csv) under `source/` using the local names in its file column. Get [Susewind_Assembly_Constituencies_2014.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral/constituencies/Susewind_Assembly_Constituencies_2014.parquet). District and Parliamentary geometries are in the repository. Run from its root.

```sh
python scripts/build-building-panels.py source geometry cache out --ac Susewind_Assembly_Constituencies_2014.parquet
```

The shared boundary preparation script repairs invalid geometry, records hashes and preserves the nightlights region identifiers. The all-zero district identifier is an unassigned area and is excluded. The builder checks grid alignment, uses centre-based masks and sums horizontal pixel runs with integer prefix sums. Regions are evaluated independently, without reallocating overlapping cells. The builder checks three regional windows per raster against direct masked reads, verifies cell counts and unique keys, and generates the website preview and a manifest. The manifest includes the checksum of the local geometry preparation record alongside the 24 source grid hashes. The published series and unit conversions were also checked against the intermediate sums and direct raster samples.
