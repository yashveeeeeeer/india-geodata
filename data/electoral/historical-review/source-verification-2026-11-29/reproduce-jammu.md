# Reproduce Jammu's research footprint and panels

The [Jammu research release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-jammu-2026-11) contains the boundary, all five panel products and verification records. The source archives already exist in INDIA_GIS and remain unchanged.

The builder reads DataMeet's `india_pc_2019.shp` and PMGSY's `Bound_Block/JammuAndKashmir.zip`, verifies their pinned component hashes, and unions the Jammu base with blocks 4348 and 7934. It verifies the reviewed output WKB, preserves the full base, and records `geometry_repaired=True`. It performs no coordinate transformation, map tracing, fitting or clipping to a neighbour.

```sh
python scripts/build-jammu-research-pc.py --datameet SOURCES/india_pc_2019.shp --blocks SOURCES/JammuAndKashmir.zip --output jammu-input.parquet
python scripts/prepare-research-nightlights.py --input jammu-input.parquet --metadata data/electoral/historical-review/source-verification-2026-11-29/jammu-build-input.json --registry CACHE/nightlights-extended/geometry-latest/editions.json --output BUILD
python scripts/build-historical-nightlights.py --geometry BUILD/geometry --cache CACHE/ntl --original-build CACHE/boundary-nightlights --verified-build CACHE/nightlights-extended --output BUILD
python scripts/build-viirs-partial-year.py --geometry BUILD/monthly-geometry --monthly CACHE/nightlights-extended/monthly --output BUILD/monthly-panels
```

Use the original [boundary nightlights workflow](../../../remote-sensing/nightlights-boundaries/README.md) to obtain the pinned raster cache and masks. The separate `scripts/verify-jammu-research-nightlights.py` audit uses direct pixel-centre tests and independently stacks the monthly observations. Its command help lists the original-source paths. The audit checks 115 annual records and 11 monthly/partial records, every metric, coverage field, repaired-geometry flag and source date.

This is a fixed coarse research footprint for the 2004 seat identity. Source file revisions are not survey dates. Exact historical and administered extents remain unverified; the geographic review retains the forest limitation, all four raw settlement failures and the coarse reference-line disagreements. Successful raster checks do not remove them.

Source attribution remains DataMeet Trust, CC BY-SA 2.5 India, and Ministry of Rural Development PMGSY, 2022 citation, Government Open Data License India. Original raster terms remain separate. No source-map image is redistributed.
