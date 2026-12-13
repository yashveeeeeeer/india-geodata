"""Separate WFP reporting levels while preserving the published observation IDs."""
import argparse
import zipfile
from pathlib import Path

import pandas as pd

from india_release import digest, gis, manifest, points, table

SOURCES = {
    "wfp_food_prices_ind.csv": "b9a197bc7cb5fa72342c960721057ecb308e0d8d1944cd616b2f8be1d2f06fe9",
    "wfp_markets_ind.csv": "83f6cbe7144376bb792f3e1251a8752ba2b08c7e183f4a5ac4bdbc5be093f46c",
}


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    files = [source / f for f in SOURCES]
    if any(digest(p) != SOURCES[p.name] for p in files):
        raise ValueError("Review reporting levels and periods before updating the WFP edition")
    prices, directory = (pd.read_csv(p) for p in files)
    if not directory.market_id.is_unique or not directory.countryiso3.eq("IND").all():
        raise ValueError("Invalid market directory")
    reference = directory.set_index("market_id").reindex(prices.market_id)
    for field in ("market", "longitude", "latitude", "admin1", "admin2"):
        if not prices[field].equals(reference[field].reset_index(drop=True)):
            raise ValueError(f"Directory mismatch for {field}")
    keys = ["date", "market_id", "commodity_id", "pricetype", "unit"]
    if (prices.duplicated(keys).any() or not prices.currency.eq("INR").all()
            or not prices.price.gt(0).all() or not prices.priceflag.eq("actual").all()):
        raise ValueError("Review price series and keys")

    zones = prices.market.str.endswith(" Zone")
    country = prices.market.eq("National Average")
    if set(prices.loc[zones, "market_id"]) != set(range(9638, 9643)):
        raise ValueError("Unexpected zone codes")
    # Zone coordinates and administrative names refer to representative points.
    drop = ["longitude", "latitude", "admin1", "admin2"]
    local = prices[~(zones | country)].copy()
    regional = prices[zones].drop(columns=drop).rename(columns={"market": "zone", "market_id": "zone_id"})
    national = prices[country].drop(columns=drop)
    if (len(local), len(regional), len(national)) != (210382, 4994, 775):
        raise ValueError("Reporting level totals changed")
    if local.date.max() >= regional.date.min() or local[drop].isna().any().any():
        raise ValueError("Check market coverage")
    coverage = local.groupby("market_id").agg(first_month=("date", "min"), last_month=("date", "max"),
                                              observations=("date", "size"), commodities=("commodity_id", "nunique"))
    market = directory.merge(coverage, on="market_id", validate="one_to_one")
    if len(market) != 164 or market.observations.sum() != len(local):
        raise ValueError("Incomplete market join")
    table(out / "markets.csv", market)
    gis(out / "markets.gpkg", points(market.copy()))
    table(out / "market-prices.csv", local)
    table(out / "zone-prices.csv", regional)
    table(out / "national-average.csv", national)
    with zipfile.ZipFile(out / "wfp-source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for p in files:
            archive.write(p, p.name)
    manifest(out, files, dict(observations=len(prices), markets=len(market), market_rows=len(local),
                              zone_rows=len(regional), national_rows=len(national),
                              commodities=prices.commodity_id.nunique(),
                              last_market_date=local.date.max(), first_zone_date=regional.date.min(),
                              last_zone_date=regional.date.max()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
