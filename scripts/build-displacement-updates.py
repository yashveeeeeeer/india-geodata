"""Index IDMC India updates without accumulating overlapping estimates."""
import argparse
import shutil
from pathlib import Path

import pandas as pd

from india_release import digest, manifest, table


def build(source, out):
    path = source / "ind_idmc_idu_events.csv"
    if digest(path) != "13a6600f30dd81c66343b7f6bb63163cc8d6141b4262a28ad440e3002b6fa327":
        raise ValueError("Review source edition and reporting roles")
    out.mkdir(parents=True, exist_ok=True)
    rows = pd.read_csv(path, dtype=str, keep_default_na=False)
    primary = rows.role.eq("Recommended figure")
    other = rows.role.eq("Triangulation")
    if (not rows.iso3.eq("IND").all() or not rows.id.is_unique or not (primary | other).all()
            or rows.event_id.eq("").any() or not pd.to_numeric(rows.figure).ge(0).all()):
        raise ValueError("Invalid reports or evidence roles")
    events = rows.assign(recommended=primary, triangulation=other).groupby("event_id")
    if events[["event_name", "displacement_type"]].nunique().max().max() > 1:
        raise ValueError("Event metadata differ within an event")
    index = events.agg(event_name=("event_name", "first"), displacement_type=("displacement_type", "first"),
                       first_date=("displacement_date", "min"), last_date=("displacement_date", "max"),
                       recommended_rows=("recommended", "sum"), triangulation_rows=("triangulation", "sum"))
    if (len(index) != 546 or int(primary.sum()) != 572 or int(other.sum()) != 376
            or (index.recommended_rows + index.triangulation_rows).sum() != len(rows)):
        raise ValueError("Report counts changed")
    table(out / "events.csv", index.reset_index().sort_values(["first_date", "event_id"]))
    table(out / "recommended.csv", rows.loc[primary])
    table(out / "triangulation.csv", rows.loc[other])
    shutil.copyfile(path, out / path.name)
    manifest(out, [path], dict(events=len(index), reports=len(rows), recommended=int(primary.sum()),
             triangulation=int(other.sum()), events_with_recommendation=int(index.recommended_rows.gt(0).sum()),
             state_level=int(rows.locations_accuracy.eq("State/Region/Province (ADM1)").sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
