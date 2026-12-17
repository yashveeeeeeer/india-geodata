# Satellite Flood Maps (EOS-RS)

The Earth Observatory of Singapore Remote Sensing Lab (EOS-RS) used Sentinel-1 radar imagery to identify likely flooding. These preliminary maps can include false positives and missed flooding. They cannot establish damage.

| Area | Observation | Edition |
| --- | --- | --- |
| [New Delhi](https://data.humdata.org/dataset/eos-rs-india-floods-jul-2023) | 12 July 2023 | v0.9 |
| [Odisha, Cyclone Dana](https://data.humdata.org/dataset/eos-rs-india-cyclone-dana-floods-oct-2024) | 28 October 2024 | v0.9 |
| [Northern Haryana](https://data.humdata.org/dataset/eos-rs-india-floods-jul-2023) | 12 July 2023 | v0.4, superseded, archive only |

The single-band Cloud Optimized GeoTIFFs retain the grid of each source map. A value of 1 is a light blue pixel in the original map. Zero is NoData. Unmarked areas may also have flooded. Use the ZIP files for the original maps, legends and interpretation notes. The index records each footprint, version and status.

EOS-RS via HDX (CC BY). Contains modified Copernicus Sentinel data (2022–2024) processed by ESA and analysed by EOS-RS. The northern Haryana map uses the Advanced Rapid Imaging and Analysis (ARIA) system developed at NASA’s Jet Propulsion Laboratory, California Institute of Technology, and modified at EOS-RS.

## Rebuild

Place all three original ZIP files in `source/` without extracting them. Run from the repository root with `requirements-constituency-data.txt` installed.

```sh
python scripts/build-flood-proxies.py source out
```

Each derived raster matched the source grid and visibility mask pixel for pixel. The three original ZIP archives passed byte comparisons and integrity checks.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-flood-proxies/)
