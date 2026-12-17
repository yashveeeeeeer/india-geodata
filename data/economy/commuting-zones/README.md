# Commuting Zones (Meta)

[Data for Good at Meta](https://dataforgood.facebook.com/dfg/tools/commuting-zones) groups locations into commuting zones using [aggregated estimates of where people live and work](https://ai.meta.com/ai-for-good/docs/methodology-commuting-zones/). The March 2023 file contains 164 zones labelled India. Their boundaries can cross district and state lines.

Join the map and tables on `fbcz_id`. The map preserves the source names and IDs. Clipping to the [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) changed 69 polygons. The zones together cover 94.4% of that outline. The provider excludes some geographies.

The overlap table uses [2011 Census districts](https://github.com/datameet/maps/tree/master/Districts) clipped to the same outline. Keep `district_id` as three digits. Areas are in square kilometres, measured in EPSG:6933. `district_pct` is the share of district area in a zone. Shares may sum to less than 100%. They cannot be used to count commuters.

[Meta via HDX](https://data.humdata.org/dataset/commuting-zones), CC BY. DataMeet Maps, 2011 Census districts (CC BY 2.5 India) and India SOI outline (CC BY 4.0).

## Rebuild

Place `data-for-good-at-meta-commuting-zones-march-2023.csv` from HDX in `source/`. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-commuting-zones.py source out
```

All 164 zone IDs are unique. The 1,733 intersections cover parts of all 640 districts. No district’s area shares exceed 100% in total before rounding.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-commuting-zones/)
