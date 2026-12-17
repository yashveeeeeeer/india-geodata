"""One District One Product, version 33. Retain the published serial numbers."""
import pandas as pd

from district_tables import link, tables
from layers import csv, export, inputs


def products(source, out):
    rows = [row for row in tables(source / "raw-odop-v33.pdf")
            if len(row) == 6 and row[0].isdigit()]
    data = pd.DataFrame(rows, columns=["serial", "state", "district", "product", "category", "sector"])
    data["serial"] = data.serial.astype(int)
    assert data.serial.tolist() == list(range(1, 1244))
    assert data.category.value_counts().to_dict() == {
        "Primary": 773, "Secondary": 320, "Tertiary": 103, "Others": 47}
    assert not data.duplicated(["state", "district", "product"]).any()
    areas = link(source, data)
    assert data.loc[data.serial.between(59, 61), "dist_lgd"].eq(755).sum() == 3
    assert data.loc[data.serial.eq(286), "match"].item() == "ambiguous"
    assert data.loc[data.serial.eq(290), "dist_lgd"].item() == 763
    csv(out, "district-products", data)
    mapped = data.dropna(subset=["dist_lgd"])
    keys = ["state_lgd", "dist_lgd"]
    assert not mapped.duplicated([*keys, "product"]).any()
    summary = mapped.groupby(keys).agg(product_count=("serial", "size"),
                                       products=("product", " | ".join)).reset_index()
    primary = mapped.loc[mapped.category == "Primary", [*keys, "state", "product", "sector"]]
    assert len(summary) == len(primary) and not primary.duplicated(keys).any()
    result = areas.merge(summary, on=keys, validate="1:1").merge(primary, on=keys, validate="1:1")
    assert result.product_count.sum() == len(mapped)
    export(out, "district-products", result.rename(columns={"product": "primary_product",
                                                            "sector": "primary_sector"}))


if __name__ == "__main__":
    products(*inputs("economy/district-products"))
