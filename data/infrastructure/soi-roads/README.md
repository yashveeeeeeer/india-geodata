# SOI Roads and Transport Structures

Road network and transport infrastructure extracted from Survey of India topographic maps.

All files are distributed via GitHub Releases.

## Release Tag

`infra/soi-roads`

## Datasets

| Dataset | Description | Geometry |
|---------|-------------|----------|
| SOI_Roads | Road network polylines | LineString |
| SOI_Tracks | Unpaved tracks and trails | LineString |
| SOI_Bridges | Bridge locations | Point/LineString |
| SOI_Tolls | Toll locations | Point |
| SOI_Passes | Mountain pass locations | Point |
| SOI_Causeways | Causeway structures | Point/LineString |
| SOI_Culverts | Culvert structures | Point |
| SOI_Viaducts | Viaduct structures | Point/LineString |
| SOI_Fords | River ford crossings | Point |
| SOI_Routes_over_glaciers | Routes traversing glaciers | LineString |

The fords layer has GeoJSONL.7z and PMTiles downloads. The other nine source layers also have Parquet files.

## Line geometry checks

The cleaned glacier routes file omits two collapsed lines and retains the usable segment of route 243.

| Original GeoParquet | Cleaned GeoParquet | Rows before and after |
| --- | --- | ---: |
| [SOI_Routes_over_glaciers.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/soi-roads/SOI_Routes_over_glaciers.parquet) | [cleaned-SOI_Routes_over_glaciers.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/soi-roads/cleaned-SOI_Routes_over_glaciers.parquet) | 263 to 261 |

A component with all vertices at one coordinate cannot describe a route. The separate line extracts keep all other vertices, their order and the original attributes. Record IDs are local to each layer.

See the [affected IDs and build steps](../soi-line-checks.md). The GeoJSONL archives and vector tiles retain the original geometry.

## Download

```bash
gh release download infra/soi-roads --repo yashveeeeeeer/india-geodata
```

## Sources

- **Survey of India** -- https://indiamaps.gov.in/
- **indian_transport** by ramSeraph -- https://github.com/ramSeraph/indian_transport

## License

**CC0 1.0** (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infra-soi-roads/)
