# Google Open Buildings India 2023

Building footprint polygons for India derived from Google Research Open Buildings V3. ML-detected footprints from satellite imagery.

## Contents

| Item | Details |
|------|---------|
| **Assets** | 47 downloads and the original mosaic index |
| **Total size** | 66.3 GiB |
| **Formats** | Parquet, PMTiles |

[Download from India GeoData](https://github.com/yashveeeeeeer/india-geodata/releases/tag/buildings/google)

Use `google-open-buildings-india-2023.parquet.meta.json` to find the bounding box of each of the 32 Parquet files. For map display, keep all 13 PMTiles files beside the [checked mosaic index](https://github.com/yashveeeeeeer/india-geodata/releases/download/buildings/google/google-open-buildings-india-2023.checked.mosaic.json).

The original index omits 13 populated tile addresses at the edges of parts 0001, 0003, 0005 and 0011. The checked index extends their bounds and the overall map extent. File names, tile contents and attribution are unchanged.

To rebuild the index, install `pmtiles==3.8.2` and run [`scripts/build-google-buildings-mosaic.py`](../../../scripts/build-google-buildings-mosaic.py) with the directory containing the original `google-open-buildings-india-2023.mosaic.json` and all 13 PMTiles files. The script writes a new file and refuses to overwrite an existing one.

## Source

- **Release:** [ramSeraph/indian_buildings -- GOBI-2023](https://github.com/ramSeraph/indian_buildings/releases/tag/GOBI-2023)
- **Upstream:** [Google Research Open Buildings V3](https://sites.research.google/open-buildings/)

## Citation

Sirko et al., Google Open Buildings -- see upstream documentation for full citation.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) -- Creative Commons Attribution 4.0 International

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/buildings-google/)
