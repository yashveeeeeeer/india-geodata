# Food Prices by Market and Zone (WFP)

The [World Food Programme (WFP)](https://data.humdata.org/dataset/wfp-food-prices-for-india) reports 216,151 monthly price observations for 41 commodities in India. Coverage varies by commodity, location and month.

| Series | Period | Observations |
| --- | --- | ---: |
| 164 named markets, retail and wholesale | January 1994 to July 2023 | 210,382 |
| Five zones, retail | August 2023 to October 2026 | 4,994 |
| National average, retail | July 2015 to June 2019 | 775 |

Join the market table to the point layer on `market_id`. T.Puram (966) and Tiruvanantapuram (968) share coordinates. The files preserve both identifiers. The original directory includes five entries with no price observations.

Zone prices cannot extend an individual market series. The zone and national tables omit representative coordinates and administrative labels. The WFP national average is a separate published series.

Compare like units and price types. `price` is in Indian rupees per reported unit (KG, L or 100 KG). `usdprice` is WFP’s corresponding US dollar value. `pricetype` distinguishes retail from wholesale.

World Food Programme, [WFP Food Prices Database](https://www.wfp.org/market-analysis), via HDX ([CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/)). Sources include India’s Department of Consumer Affairs and FAO GIEWS. India Geodata separated the series and mapped named markets. The source ZIP retains both original CSV files.

## Rebuild

Extract `wfp-source.zip` into `source/`. Run from the repository root with `requirements-constituency-data.txt` installed.

```sh
python scripts/build-wfp-prices.py source out
```

The three tables reconcile to all 216,151 source observations. Every observation ID matched the directory and all 164 market points matched their published coordinates.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-food-prices/)
