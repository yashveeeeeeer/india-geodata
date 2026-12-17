# Forest Boundaries

Forest administrative divisions, recorded forest areas, wildlife sanctuaries, and eco-sensitive zone
boundaries across India. All files are distributed via GitHub Releases only.

## Release Tag

`environment/forests`

## Datasets

| Dataset | Source | Description |
|---------|--------|-------------|
| FSI_Beats | Forest Survey of India | Forest beat boundaries |
| FSI_Divisions | Forest Survey of India | Forest division boundaries |
| FSI_Ranges | Forest Survey of India | Forest range boundaries |
| FSI_Circles | Forest Survey of India | Forest circle boundaries |
| Bharatmaps_RFA | FSI via Bharatmaps, as identified upstream | Recorded Forest Area |
| Bharatmaps_Parivesh | Bharatmaps/Parivesh | Wildlife areas, Eco Sensitive Zones |
| GatiShakti_Forests | PM GatiShakti | Forest boundaries |
| GatiShakti_Wildlife_Sanctuaries | PM GatiShakti | Wildlife sanctuary boundaries |
| GatiShakti_Eco_Sensitive_Zones | PM GatiShakti | Eco-sensitive zone boundaries |
| NCOG_Eco_Sensitive_Zones | NCOG | Eco-sensitive zone boundaries |
| SOI_Forests | Survey of India | Forest boundaries |

Each dataset is available in Parquet, PMTiles, and GeoJSONL.7z formats.

**Total:** ~39 files, ~4.4 GB

## Download

[Bharatmaps RFA Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/forests/Bharatmaps_RFA.parquet) (433,025,078 bytes) needs no extraction. The [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/forests/Bharatmaps_RFA.geojsonl.7z) must be extracted with a 7z-compatible tool first. Parquet support in GIS software depends on its GDAL build.

```bash
gh release download environment/forests --repo yashveeeeeeer/india-geodata
```

To download a specific dataset:

```bash
gh release download environment/forests --repo yashveeeeeeer/india-geodata --pattern "Bharatmaps_RFA*"
```

## What Bharatmaps RFA means

**RFA means Recorded Forest Area**, not Reserved Forest Area. [FSI's India State of Forest Report 2023, sections 1.5.1-1.5.2](https://fsi.nic.in/uploads/isfr2023/isfr_book_eng-vol-1_2023.pdf) defines RFA by government forest records. It includes reserved, protected and other recorded forests, and may include land without trees. Reserved forest is one legal classification within that broader category. Forest cover measures tree canopy irrespective of the land's recorded status, so this layer is not a forest-cover or urban-green-space inventory.

### Source trail and limits

1. **Government source, identified by the upstream maintainer:** the [Bharatmaps RFA MapServer layer 0](https://webgis1.nic.in/publishing/rest/services/bharatmapsnew/RFA/MapServer/0). A direct request timed out on 29 November 2026. Its current metadata, coverage and source terms could not be checked.
2. **Upstream distribution:** [ramSeraph/indian_admin_boundaries, forests release](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/forests) describes `Bharatmaps_RFA.geojsonl.7z` as "Recorded Forest Area from FSI" and links that service. This attribution comes from the release notes; it is not a fresh verification against the unavailable service. The checked release notes and repository do not document the original service extraction, query parameters, capture date or conversion commands.
3. **India GeoData distribution:** the [environment/forests release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/environment/forests) assets were uploaded on 8 March 2026. Their SHA-256 hashes match the archived upstream-download copies inspected for this check. A downloader in that local archive targets the upstream GitHub release API, but no execution log establishes the exact download request or date. The upload date is not the data's reference year.

The archived Parquet has **422,197 rows**: 418,292 Polygons and 3,905 MultiPolygons. Fields include `name_of_rf`, `ownership`, forest administrative names, `st_name`, `dt_name`, `state_lgd` and `dist_lgd`. A `name_of_rf` field does not establish that every feature is reserved forest. There is no observation-year or canopy-density field; the reference date and completeness remain unverified. Source `st_area(shape)` and `st_length(shape)` units are not documented in the file, so do not assume hectares or metres. The original geometry is preserved, including [2,505 polygons that fail validity checks](https://github.com/yashveeeeeeer/india-geodata/issues/83).

### Exact archived version

Checked on 29 November 2026. These identify the existing India GeoData downloads; no source files were rebuilt or replaced.

| File | Bytes | SHA-256 |
|------|------:|---------|
| `Bharatmaps_RFA.parquet` | 433025078 | `b29af35fa4ba40e689f1712239a9c269735c0755098ba97cd3f9a587ffea59a3` |
| `Bharatmaps_RFA.geojsonl.7z` | 278818341 | `f9d9900ad457045fd56b90fdd770b6791d1ff14cc3d4d53dbcd01bf79009a3c6` |
| `Bharatmaps_RFA.pmtiles` | 263075729 | `cf3e0d5c9ebd766e28dc33a2a9567b8f93aa799275796bce69beb1eac02bc4fb` |

The current upstream GeoJSONL archive was downloaded and its SHA-256 matches the archive above. Upstream's current Parquet is a different version: 569,219,858 bytes, SHA-256 `7d67c39bb9775591224250bd65a2a7b0e0815c9684951213452c30cdc5533a28` according to its release metadata, uploaded on 8 March 2026 after our copy. Do not describe our Parquet as byte-identical to that current asset or infer a change in coverage from the file-size difference alone.

## Sources

- **Forest Survey of India (FSI)** -- Administrative forest divisions
- **Bharatmaps RFA** -- Recorded Forest Area from FSI, according to the upstream release
- **Bharatmaps / Parivesh** -- MoEFCC regulated areas
- **PM GatiShakti National Master Plan** -- Infrastructure planning layers
- **Survey of India (SOI)** -- Topographic forest boundaries
- **National Centre for Geo-informatics (NCOG)** -- Eco-sensitive zones

## License

**CC0** (Public Domain)

For Bharatmaps RFA, this is the [upstream maintainer's CC0 statement](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md), which relinquishes the maintainer's rights and requests attribution to the DataMeet community and original government sources. Retain attribution to FSI, Bharatmaps/NIC, DataMeet and the upstream mirror. It does not independently establish the government service's redistribution terms; public download access and research use are separate from that question.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-forests/)
