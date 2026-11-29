# Puducherry later-map research footprint

A reproducible fixed whole-UT proxy for the 2004 seat identity. Exact 2004 Yanam jurisdiction remains unresolved: Census 2001 counted 17 sqkm and recorded 13 disputed sqkm outside both states. Source geometry dates are later.

The build retains 18 non-Yanam DataMeet components, adds one corroborated 0.024 sqkm SOI enclave, and refines southern Yanam using sampled Government of Puducherry administrative lines mapped in 2017-18. The 22 resulting components were checked against 59 official institution points, additional locality evidence, registered map grids and unused boundary samples. These checks do not certify every edge or the historical dispute.

Run from this directory with GeoPandas, Shapely, NumPy and pyproj:

```sh
python scripts/build_proxy.py --evidence evidence --output output
python scripts/verify_proxy.py --evidence evidence --candidate output/puducherry-later-map-proxy.parquet --output output/verification.json
python scripts/audit_lineage.py --evidence evidence --candidate output/puducherry-later-map-proxy.parquet --output output/lineage.json
```

The evidence manifest pins input subsets, coordinate interpretations, controls and source declarations. No original map images are included. The reproduced geometry WKB hash is `a4251e98815a00e866d21a8cdec09e1a23f429999a399c3f6c6e9a4ef9e91acf`; the release adds standard region metadata before computing nightlights.

[Boundary and matching data](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-puducherry-2026-11). Read SOURCE_TERMS.md for separate source conditions and the independently reviewed DSTE policy. The public code builds and checks files; it does not upload them.
