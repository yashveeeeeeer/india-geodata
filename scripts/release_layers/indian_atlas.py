"""Index distinct Indian Atlas editions even when they share a scan or footprint."""
from layers import inputs
from sheet_index import publish, sheets


def build(source, out):
    frame, props = sheets(source, "indian-atlas", "indian-atlas-253k", 998, 253440)
    frame["sheet"] = props.sheet
    frame["edition_id"] = props.edition_id
    frame["date_label"] = props.date_label
    frame["publication_year"] = props.publication_year.replace("", None)
    frame["additions_year"] = props.additions_year.replace("", None)
    assert frame.sheet.nunique() == 124 and frame.edition_id.nunique() == len(frame)
    assert frame.publication_year.isna().equals(frame.date_label.eq("Undated"))
    assert frame.publication_year.dropna().str.fullmatch("[0-9]{4}").all()
    assert frame.scan_url.nunique() == 936 and frame.raster_url.nunique() == len(frame)
    publish(out, "indian-atlas", frame)


if __name__ == "__main__":
    build(*inputs("reference/indian-atlas"))
