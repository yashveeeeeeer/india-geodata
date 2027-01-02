# Estimated Building Heights, 2020

Estimated heights in metres for 27,859,449 building footprints in the Indian extract of 3D-GloBFP. The estimates describe the model year 2020.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/buildings-estimated-heights/)

## Downloads

Choose one GIS format and use all its numbered parts. Both formats use WGS84 longitude and latitude. GeoParquet uses the default OGC:CRS84 and GeoPackage uses EPSG:4326. Each CSV counts input rows by file and result. Repair and boundary counts refer to mapped records.

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-estimated-heights-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-01.gpkg.zip) | 7,458,038 | GeoPackage · ZIP | 832.1 MB |
| [cleaned-estimated-heights-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-01.parquet) | 7,458,038 | GeoParquet | 648.7 MB |
| [cleaned-estimated-heights-02.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-02.gpkg.zip) | 7,151,555 | GeoPackage · ZIP | 832.9 MB |
| [cleaned-estimated-heights-02.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-02.parquet) | 7,151,555 | GeoParquet | 659.9 MB |
| [cleaned-estimated-heights-03.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-03.gpkg.zip) | 7,565,033 | GeoPackage · ZIP | 835.5 MB |
| [cleaned-estimated-heights-03.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-03.parquet) | 7,565,033 | GeoParquet | 646.6 MB |
| [cleaned-estimated-heights-04.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-04.gpkg.zip) | 5,675,440 | GeoPackage · ZIP | 597.7 MB |
| [cleaned-estimated-heights-04.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-04.parquet) | 5,675,440 | GeoParquet | 456.9 MB |
| [cleaned-estimated-heights-05.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-05.gpkg.zip) | 9,383 | GeoPackage · ZIP | 1020 KB |
| [cleaned-estimated-heights-05.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-05.parquet) | 9,383 | GeoParquet | 794 KB |
| [cleaned-estimated-heights-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-estimated-heights-2027-01/cleaned-estimated-heights-index.csv) | 9 | CSV | 547 B |
| [raw-3D-GloBFP-India.00.parquet](https://github.com/ramSeraph/essd_copernicus_building_heights_india/releases/download/3d-globfp-india/3D-GloBFP-India.00.parquet) | 13,812,339 | GeoParquet | 1.4 GB |
| [raw-3D-GloBFP-India.01.parquet](https://github.com/ramSeraph/essd_copernicus_building_heights_india/releases/download/3d-globfp-india/3D-GloBFP-India.01.parquet) | 14,086,661 | GeoParquet | 1.3 GB |

## Reading the data

Each footprint has a modelled height. Coverage is much denser in parts of northern India. Gaps in the source outlines do not establish an absence of buildings.

Use source_file and source_row to find the original record. Row numbers start at 1. Use height_m for metres. The original FID repeats. Part 05 contains 9,383 footprints beyond the national outline that fall within both a state and a matching LGD district.

## Checks

The map excludes 39,551 of 27,899,000 records (66 records with conflicting heights, 35,885 repeated shapes, 3,565 without boundary confirmation and 35 unresolved shapes). Repairs to 1,302 mapped polygons changed area by at most 1% in EPSG:6933. The 1,384 features marked crosses_outline retain their full source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the [build script](../../../scripts/release_layers/estimated_heights.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/estimated_heights.py source output
```

## Sources

- [3d globfp india](https://github.com/ramSeraph/essd_copernicus_building_heights_india/releases/tag/3d-globfp-india) · Yangzi Che and co-authors via Indian Open Maps
- [3D-GloBFP, 2024 data description](https://essd.copernicus.org/articles/16/5357/2024/) · Yangzi Che and co-authors
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

Yangzi Che and co-authors via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
