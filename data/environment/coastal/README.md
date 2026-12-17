# Coastal Regulation Zone (CRZ) Boundaries

Coastal Regulation Zone boundaries, regulation lines, and coastal zone management plan data.
All files are distributed via GitHub Releases only.

## Release Tag

`environment/coastal`

## Original files

The [release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/environment/coastal) includes 21 original files. The three line layers and three zone layers each have a Parquet, a GeoJSONL archive and a PMTiles map. The Goa CRZ map has a 7z archive and a PMTiles map. The Goa CZMP 2019 land use map is available as PMTiles.

## Line measurements

In 36 records, every vertex lies at the same position. The cleaned GeoParquets leave those records out. Each retained line keeps its original coordinates, attributes and position relative to other retained rows. Use the original files for source record counts. The cleaned downloads cover line layers only.

| Layer | Original Parquet | Omitted | Cleaned Parquet |
| --- | ---: | ---: | ---: |
| Bharatmaps Parivesh CRZ 2019 | [10,600 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/Bharatmaps_Parivesh_CRZ2019_Regulatory_Lines.parquet) | 2 | [10,598 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/cleaned-Bharatmaps_Parivesh_CRZ2019_Regulatory_Lines.parquet) |
| Bharatmaps Parivesh CRZ | [38,930 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/Bharatmaps_Parivesh_CRZ_Regulatory_Lines.parquet) | 23 | [38,907 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/cleaned-Bharatmaps_Parivesh_CRZ_Regulatory_Lines.parquet) |
| NCSCM CRZ | [43,737 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/NCSCM_CRZ_Regulation_Lines.parquet) | 11 | [43,726 rows](https://github.com/yashveeeeeeer/india-geodata/releases/download/environment/coastal/cleaned-NCSCM_CRZ_Regulation_Lines.parquet) |

The NCSCM line archive has 43,743 records. The original Parquet has 43,737. The [six-record discrepancy](https://github.com/yashveeeeeeer/india-geodata/issues/178) predates this filter. The cleaned Parquet starts from the 43,737 original Parquet records. No absent features were inferred.

### Rebuild from the three original Parquets

Run from the repository root with Python 3.12, PyArrow 26.0.1 and Shapely 2.2.0. Put the three original Parquets in `source` and use an empty output directory.

```bash
python scripts/clean_coastal_lines.py source output
```

The script checks the SHA-256 digest and zero-based row offsets for each input. It stops if the source changes, another kind of invalid line appears or the extent changes. It creates separate files and refuses to overwrite existing outputs.

## Download

```bash
gh release download environment/coastal --repo yashveeeeeeer/india-geodata
```

To download a specific dataset:

```bash
gh release download environment/coastal --repo yashveeeeeeer/india-geodata --pattern "NCSCM_CRZ_Regulation_Zones*"
```

## Sources

- **National Centre for Sustainable Coastal Management (NCSCM)** -- CRZ mapping and CZMP data
- **Bharatmaps / Parivesh (MoEFCC)** -- CRZ regulatory boundaries

## License

**CC0** (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-coastal/)
