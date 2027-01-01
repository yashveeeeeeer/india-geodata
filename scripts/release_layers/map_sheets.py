"""Topographic sheet indexes. Catalogue dates do not describe field surveys."""
from layers import inputs
from sheet_index import publish, sheets


def build(source, out):
    frame, props = sheets(source, "open-series", "india-topo-50k", 4524, 50000)
    assert set(props.edition.dropna()) == {"1", "2", "NA"}
    frame["edition"] = props.edition.where(props.edition.isin(["1", "2"]))
    frame["sheet_year"] = props.year.where(props.year.str.fullmatch("[0-9]{4}"))
    assert frame.sheet_year.notna().sum() == 4404 and frame.edition.notna().sum() == 4405
    publish(out, "open-series", frame)

    frame, _ = sheets(source, "flood-risk", "india-topo-25k-nhp", 4582, 25000)
    publish(out, "flood-risk", frame)

    frame, props = sheets(source, "coalfields", "india-topo-5k-cmpdi", 1430, 5000)
    frame["coalfield"] = props.field
    frame["sheet_code"] = props.sheet_id
    assert frame.coalfield.nunique() == 12 and frame.sheet_code.nunique() == len(frame)
    publish(out, "coalfields", frame)


if __name__ == "__main__":
    build(*inputs("reference/map-sheets"))
