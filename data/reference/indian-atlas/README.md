# Indian Atlas Sheet Editions

The Indian Atlas index covers 998 editions of 124 sheets at four miles to the inch. Each record links to a scan and a georeferenced copy.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/reference-indian-atlas/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-indian-atlas-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-indian-atlas-2027-01/cleaned-indian-atlas-lookup.csv) | 998 | CSV | 441 KB |
| [cleaned-indian-atlas.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-indian-atlas-2027-01/cleaned-indian-atlas.gpkg.zip) | 998 | GeoPackage · ZIP | 8.4 MB |
| [cleaned-indian-atlas.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-indian-atlas-2027-01/cleaned-indian-atlas.parquet) | 998 | GeoParquet | 7.0 MB |
| [raw-indian-atlas.parquet](https://github.com/ramSeraph/india_topo_maps/releases/download/253k-indian-atlas-georef/Indian_Atlas_253k.stac.parquet) | 998 | GeoParquet | 11.7 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-indian-atlas-2027-01/raw-sources.csv) | 1 | CSV | 309 bytes |

## Reading the data

One footprint per catalogue item. The CSV lists the bounding coordinates of each footprint.

The date_label field includes later additions where recorded. Use publication_year to select original publication dates. A footprint approximates the visible area. Historical survey positions can differ from present locations.

## Checks

The index contains 936 distinct scan links. Several frames can come from the same scan. Two editions of sheet 088 share a footprint. Both remain identifiable by edition and date. Undated copies have a blank publication year.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

From the repository root, run the [build script](../../../scripts/release_layers/indian_atlas.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/indian_atlas.py source output
```

## Sources

- [Indian Atlas 253k index](https://github.com/ramSeraph/india_topo_maps/releases/tag/253k-indian-atlas-georef)

## Terms

East India Company and Survey of India via Indian Open Maps. Credit to the DataMeet community. The maps remain with the publisher. Check the original provider’s terms before reusing imagery.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
