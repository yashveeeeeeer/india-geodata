"""Coastal plan sheet footprints, including offshore sheets and clipped editions."""
from layers import inputs
from sheet_index import publish, sheets


def build(source, out):
    frame, props = sheets(source, "coastal-plan", "india-czmp-25k", 1007, 25000)
    frame["open_series_code"] = props.osm_sheet_id
    assert frame.open_series_code.nunique() == 969 and frame.open_series_code.notna().all()
    publish(out, "coastal-plan", frame)

    frame, _ = sheets(source, "goa-plan", "goa-czmp-2019-4k", 254, 4000)
    publish(out, "goa-plan", frame)


if __name__ == "__main__":
    build(*inputs("environment/coastal-sheets"))
