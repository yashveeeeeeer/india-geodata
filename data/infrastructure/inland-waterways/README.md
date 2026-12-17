# Inland Waterways

Inland waterway routes, navigation infrastructure, and ferry services from WRIS and Survey of India.

All files are distributed via GitHub Releases.

## Release Tag

`infra/inland-waterways`

## Datasets

| Dataset | Description | Source |
|---------|-------------|--------|
| WRIS_Waterways | Inland waterway routes | WRIS |
| WRIS_Waterways_with_depth | Waterways with minimum depth | WRIS |
| WRIS_Navigation_Canals | Navigation canals | WRIS |
| WRIS_Waterway_facilities | Terminals, lighthouses, jetties, beacons | WRIS |
| WRIS_Spurs | Spur structures | WRIS |
| SOI_Navigation_Locks | Navigation lock locations | Survey of India |
| SOI_Ferries | Ferry route lines | Survey of India |
| SOI_Steamer_service | Steamer service routes | Survey of India |
| SOI_Waterway_facilities | Lighthouses, jetties, buoys, beacons | Survey of India |

Each dataset is available in Parquet, PMTiles, and GeoJSONL.7z formats.

## Line geometry checks

The cleaned ferry and steamer files omit 10 rows with no usable line. Two ferry routes retain only their nonzero segments.

| Original GeoParquet | Cleaned GeoParquet | Rows before and after |
| --- | --- | ---: |
| [SOI_Ferries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/inland-waterways/SOI_Ferries.parquet) | [cleaned-SOI_Ferries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/inland-waterways/cleaned-SOI_Ferries.parquet) | 9,517 to 9,509 |
| [SOI_Steamer_service.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/inland-waterways/SOI_Steamer_service.parquet) | [cleaned-SOI_Steamer_service.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/infra/inland-waterways/cleaned-SOI_Steamer_service.parquet) | 295 to 293 |

A component with all vertices at one coordinate cannot describe a route. The separate line extracts keep all other vertices, their order and the original attributes. Record IDs are local to each layer.

See the [affected IDs and build steps](../soi-line-checks.md). The GeoJSONL archives and vector tiles retain the original geometry.

## Download

```bash
gh release download infra/inland-waterways --repo yashveeeeeeer/india-geodata
```

## Sources

- **Water Resources Information System (WRIS)** -- https://indiawris.gov.in/
- **Survey of India** -- https://indiamaps.gov.in/
- **indian_transport** by ramSeraph -- https://github.com/ramSeraph/indian_transport

## License

**CC0 1.0** (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infra-inland-waterways/)
