# WRI power plants in India

This historical edition preserves every record with country code IND in the [Global Power Plant Database v1.3.0](https://datasets.wri.org/datasets/global-power-plant-database). WRI [discontinued updates](https://github.com/wri/global-power-plant-database). Keep this edition separate from the earlier 534-point collection. The inventories overlap and their coverage differs.

## Reading the files

- Use `gppd_idnr` as the identifier. All 1,589 are unique. Shared coordinates can represent several facilities.
- `capacity_mw` measures installed capacity. Reported `generation_gwh_*` and modelled `estimated_generation_gwh_*` are distinct. Blank values are unknown.
- `inside_outline` flags the result of testing the original coordinates against the DataMeet SOI variant. Five points fall outside. Their coordinates have been retained.
- Read `district_id` as text. A unique Census 2011 polygon matched 1,582 points. Seven district assignments are blank. The fuel summary includes all 1,589 records.

## Sources and reuse

Global Energy Observatory, Google, KTH Royal Institute of Technology in Stockholm, Enipedia and World Resources Institute. Global Power Plant Database, version 1.3.0, 2 June 2021. Copyright 2018-2021 World Resources Institute and Data Contributors. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). India Geodata selected India, added spatial checks and summarised fuels. Credit [DataMeet Maps](https://github.com/datameet/maps) for the national outline (CC BY 4.0) and district reference (CC BY 2.5 India).

## Rebuild

Install `requirements-constituency-data.txt` with Python 3.12. Download the original v1.3.0 ZIP from WRI. Run from the repository root with a fresh output folder.

```sh
python scripts/build-wri-india.py globalpowerplantdatabasev130.zip output
```

The builder checks the original archive hash and reopens every output. The release manifest records checksums for each format.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-wri-plants/)
