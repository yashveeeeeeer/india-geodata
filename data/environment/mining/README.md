# India mining land footprints (2019 imagery)

This is the India selection of **Maus et al. (2022), Global-scale mining polygons, version 2**, published by PANGAEA. It contains **1,204 polygons** and **2,293.408481 km2** of publisher-reported mining land area. [Download guide](https://yashveeeeeeer.github.io/india-geodata/mining/).

These are imagery-based mining land footprints, including pits, waste and tailings areas, ponds and processing infrastructure. They are **not the PM GatiShakti layer, legal lease boundaries, or a list of currently operating mines**. No mineral-occurrence layer is included. For route planning, use these historical footprints as an initial screening layer; they do not establish present activity, ownership, access or clearance requirements.

## Files and fields

| File | Contents |
| --- | --- |
| [india_mining_polygons_maus_v2_2019.gpkg](india_mining_polygons_maus_v2_2019.gpkg) | India polygons; layer `mining_polygons` |
| [india_mining_polygons_maus_v2_2019.geojson](india_mining_polygons_maus_v2_2019.geojson) | The same polygons and attributes |
| [source/global_mining_area_per_country_v2.csv](source/global_mining_area_per_country_v2.csv) | Original, unchanged global country summary |
| [validation.json](validation.json) | Source and output checks, sizes, hashes and positional checks |
| [SHA256SUMS.txt](SHA256SUMS.txt) | Download checksums |
| [SOURCES.md](SOURCES.md) | Official mining layer investigation and remaining access gap |

| Field | Meaning |
| --- | --- |
| `FID` | Original numeric source feature ID, not a mine or lease identifier. Stored as the GeoPackage primary key and as both GeoJSON `id` and property `FID`. The source GeoPackage names its primary key `fid`. |
| `ISO3_CODE` | Original country assignment; `IND` for all selected features |
| `COUNTRY_NAME` | `India` |
| `AREA` | Original publisher area in square kilometres; retained without recalculation |
| geometry | Polygon coordinates in WGS 84, EPSG:4326; longitude then latitude |

There are no mine names, minerals, operators, lease dates, operating-status fields, or per-feature observation dates. A polygon count is not a mine count.

## Coverage and processing

The source uses the 2019 Sentinel-2 cloudless mosaic at 10 m resolution, supported by other imagery. Its search area was limited to 10 km around 34,820 mining coordinates; coverage is not exhaustive. The dataset was published on 14 March 2022. Retrieval and verification here: 29 November 2026. These dates do not make the observations current to 2026.

The extraction selects `ISO3_CODE = 'IND'` from the 44,929-feature global GeoPackage. It preserves source IDs, attributes and geometry coordinates, without clipping to an India boundary, repairing, simplifying or inventing polygons. Source country assignments are retained. The global GeoPackage is linked upstream rather than mirrored here:

- [Original global GeoPackage](https://download.pangaea.de/dataset/942325/files/global_mining_polygons_v2.gpkg)
- [Dataset record and methodology](https://doi.org/10.1594/PANGAEA.942325)
- [Associated paper](https://doi.org/10.1038/s41597-022-01547-4)

## Validation and reproduction

Both India files reopen with 1,204 unique source IDs and identical source coordinates and attributes. All India polygons are valid and nonempty. Counts and area sums reconcile with the source country summary for all 145 countries. All India polygons intersect the repository's India reference outline, and all representative points fall inside it. This checks gross location errors; it does not establish survey accuracy or alter country assignments.

The independent WGS 84 ellipsoidal area check totals 2,287.244264 km2, versus 2,293.408481 km2 in the source `AREA` field. The maximum per-feature relative difference is 0.421%. The original values remain unchanged. Two invalid global source polygons fall outside the India selection and are identified in the validation report.

```sh
python -m pip install geopandas pyogrio shapely pyproj
python scripts/build-mining-footprints.py
python scripts/validate-metadata.py
```

The script downloads the two upstream files when missing, checks their reviewed SHA-256 hashes, extracts the subset and reopens both outputs. It stops if the reviewed source bytes change. `--source-dir` accepts an existing read-only source cache; `--output-dir` selects a separate output directory.

## Attribution and reuse

Maus, Victor; da Silva, Dieison M; Gutschlhofer, Jakob; da Rosa, Robson; Giljum, Stefan; Gass, Sidnei L B; Luckeneder, Sebastian; Lieber, Mirko; McCallum, Ian (2022): *Global-scale mining polygons (Version 2)* [dataset]. PANGAEA. https://doi.org/10.1594/PANGAEA.942325.

The source and this India selection are distributed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). Credit the authors, link the source and license, identify your changes, and apply the same license to adaptations. Changes here: country selection and GeoJSON/GeoPackage packaging with original numeric IDs retained. No source-author endorsement is implied. The repository's general license does not replace these dataset terms.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-mining-footprints/)
