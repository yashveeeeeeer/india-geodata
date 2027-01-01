#!/usr/bin/env python3
"""Report how stale the published air quality data is.

A feed that quietly stops updating is worse than one that is obviously missing:
the page keeps rendering, the numbers keep looking plausible, and nobody notices
for months. This is the check that makes that impossible to miss.

It watches these, because they fail separately:

  the feed    latest.json still being refreshed by the hourly job
  the record  the days behind the map and chart still reaching the present
  the strip   national.json still matching what its own source would produce
  the marks   series/index.json still listing the places that have a series
  the card    _data/air_quality.json still counting what the project holds

The third one is here because it has already happened: national.json had no
writer, so the record moved on and the strip stayed where it was, and nothing
failed. A file that is merely out of step with its own source will not announce
itself, so something has to go looking.

Prints a line per check and exits 0 when all are fresh, 1 when something is
stale, 2 when something is missing or unreadable. Intended for a scheduled
workflow that opens an issue on a non-zero exit.

--only narrows it to one of those. The hourly job uses --only feed, because it
has just touched the feed and nothing else, and a stale strip is not its business
to report on.

Usage:
    python scripts/check-aq-freshness.py [--max-age-hours 6] [--max-record-days 3]
                                         [--only feed|record|strip|marks|card]
                                         [--path docs/.../latest.json]
"""

import argparse
import json
import math
import re
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aq_national import build_national, build_series_index, build_summary  # noqa: E402


def load(path):
    """(doc, problem) -- a problem string means do not trust the doc."""
    if not os.path.exists(path):
        return None, "has never been published"
    try:
        with open(path, encoding="utf-8") as stream:
            return json.load(stream), None
    except (OSError, ValueError) as e:
        return None, str(e)


def reading(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def check_record(data_dir, max_days):
    """The map and the chart read daily/index.json and the per-year matrices.
    If the newest day they carry stops moving, the page is frozen however fresh
    the hourly feed looks."""
    doc, problem = load(os.path.join(data_dir, "daily", "index.json"))
    if problem:
        print(f"UNREADABLE record: daily/index.json {problem}")
        return 2, None
    newest = doc.get("to") if isinstance(doc, dict) else None
    if not isinstance(newest, str) or not newest:
        print("UNREADABLE record: daily/index.json carries no end date")
        return 2, None
    try:
        last = datetime.strptime(newest, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        print(f"UNREADABLE record: cannot parse end date {newest!r}")
        return 2, None

    behind = (datetime.now(timezone.utc) - last) / timedelta(days=1)
    summary = f"newest day {newest}, {behind:.1f} days back"
    if behind < -5.5 / 24:
        print(f"UNREADABLE record: future date {newest}")
        return 2, newest
    if behind > max_days:
        print(f"STALE record: {summary}")
        return 1, newest
    # The date picker uses the index, but the map reads the matrices.
    # Require an actual station observation at the claimed end of the series.
    pollutants = doc.get("pollutants")
    if not isinstance(pollutants, dict) or not pollutants:
        print("UNREADABLE record: no pollutant list")
        return 2, newest
    observed = False
    year = newest[:4]
    for key, years in pollutants.items():
        if not re.fullmatch(r"[A-Za-z0-9.]+", key) or not isinstance(years, list):
            print("UNREADABLE record: malformed pollutant index")
            return 2, newest
        if year not in years:
            continue
        matrix, problem = load(os.path.join(data_dir, "daily", f"{key}-{year}.json"))
        if problem or not isinstance(matrix, dict):
            print(f"UNREADABLE record: {key} {year} {problem or 'missing matrix'}")
            return 2, newest
        dates, values, stations = (matrix.get(k) for k in ("t", "v", "stations"))
        if (not all(isinstance(v, list) and v for v in (dates, values, stations))
                or len(dates) != len(values) or not isinstance(values[-1], list)
                or len(values[-1]) != len(stations) or not isinstance(dates[-1], str)
                or dates[-1] > newest):
            print(f"UNREADABLE record: inconsistent matrix for {key} {year}")
            return 2, newest
        if dates[-1] == newest and any(reading(v) for v in values[-1]):
            observed = True
    if not observed:
        print(f"STALE record: no station observations for {newest}")
        return 1, newest
    print(f"FRESH record: {summary}")
    return 0, newest


def check_index(data_dir):
    """series/index.json tells the map which dots have a record behind them. It
    is the file that started all this: its writer left the pipeline, nothing
    took over, and it 404ed on every page load for weeks without a murmur."""
    doc, problem = load(os.path.join(data_dir, "series", "index.json"))
    if problem:
        print(f"UNREADABLE marks: series/index.json {problem}")
        return 2
    try:
        want = build_series_index(data_dir)
    except Exception as e:
        print(f"UNREADABLE marks: cannot rebuild from series: {e}")
        return 2
    if not isinstance(doc, dict) or any(doc.get(k) != want[k] for k in ("cities", "places")):
        print("STALE marks: series/index.json disagrees with the city or place folders")
        return 1
    print(f"FRESH marks: {len(want['cities'])} cities, {len(want['places'])} places")
    return 0


def check_card(data_dir, root):
    """The Projects card prints these. It said 558 stations, a number this project
    has never held, because it was typed in rather than counted.

    Every key the summary carries is compared, so a figure added to the card is
    covered the moment build_summary starts counting it -- including the count of
    pollutants that hold every year of the span, which is what keeps the span
    from reading as a record all six have kept since 2009."""
    path = os.path.join(root, "docs", "_data", "air_quality.json")
    doc, problem = load(path)
    if problem:
        print(f"UNREADABLE card: _data/air_quality.json {problem}")
        return 2
    try:
        want = build_summary(data_dir)
    except Exception as e:
        print(f"UNREADABLE card: cannot count the project: {e}")
        return 2
    if not isinstance(doc, dict):
        print("UNREADABLE card: _data/air_quality.json is not an object")
        return 2
    # Compared by type as well as value, because 496.0 equals 496 in Python and
    # renders as "496.0" on the card.
    def same(a, b):
        return type(a) is type(b) and a == b
    off = sorted(k for k in set(want) | set(doc)
                 if not same(doc.get(k), want.get(k)))
    if off:
        print("STALE card: _data/air_quality.json disagrees on " + ", ".join(off))
        return 1
    print(f"FRESH card: {want['pollutants']} pollutants, {want['stations']} stations, "
          f"{want['cities']} cities, {want['from'][:4]} to {want['to'][:4]}, "
          f"{want['covered']}% of days well covered")
    return 0


def check_strip(data_dir):
    """national.json is a derived file, so the honest question is not whether it
    looks recent but whether it still equals what its source would produce. The
    check rebuilds it in memory and compares.

    Asking anything narrower lets the real failure through. Comparing only the
    last day passes a file that lost a year out of its middle; taking the newest
    day across all six pollutants lets one healthy pollutant vouch for five
    frozen ones. Both have already happened here."""
    doc, problem = load(os.path.join(data_dir, "daily", "national.json"))
    if problem:
        print(f"UNREADABLE strip: daily/national.json {problem}")
        return 2
    if not isinstance(doc, dict) or not doc:
        print("UNREADABLE strip: daily/national.json holds no pollutants")
        return 2

    try:
        want = build_national(data_dir)
    except Exception as e:                       # the source itself is broken
        print(f"UNREADABLE strip: cannot rebuild from series/india: {e}")
        return 2

    adrift = []
    for p in sorted(set(want) | set(doc)):
        expected, got = want.get(p), doc.get(p)
        if not isinstance(got, dict):
            adrift.append(f"{p} missing")
        elif expected is None:
            adrift.append(f"{p} no longer in the series")
        elif got.get("t") != expected["t"] or got.get("v") != expected["v"]:
            n_got = len(got.get("t") or [])
            n_want = len(expected["t"])
            adrift.append(f"{p} has {n_got} days, the series has {n_want}"
                          if n_got != n_want else f"{p} values differ")
    if adrift:
        print("STALE strip: daily/national.json disagrees with series/india -- "
              + "; ".join(adrift))
        return 1

    reach = max((s["t"][-1] for s in want.values() if s["t"]), default=None)
    if not reach:
        print("UNREADABLE strip: series/india holds no days at all")
        return 2
    days = max(len(s["t"]) for s in want.values())
    print(f"FRESH strip: matches the series, {len(want)} pollutants, "
          f"up to {days} days, reaching {reach}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-age-hours", type=float, default=6.0)
    ap.add_argument("--max-record-days", type=float, default=3.0)
    ap.add_argument("--only", choices=("feed", "record", "strip", "marks", "card"),
                    help="run just one of the checks")
    ap.add_argument("--report-only", action="store_true",
                    help="say how things stand without calling it fresh or stale")
    ap.add_argument("--path", default=os.path.join(
        "docs", "projects", "air-quality", "data", "latest.json"))
    args = ap.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, args.path)
    data_dir = os.path.dirname(path)

    want = args.only
    worst = 0
    if want in (None, "record"):
        worst = max(worst, check_record(data_dir, args.max_record_days)[0])
    if want in (None, "strip"):
        worst = max(worst, check_strip(data_dir))
    if want in (None, "marks"):
        worst = max(worst, check_index(data_dir))
    if want in (None, "card"):
        worst = max(worst, check_card(data_dir, root))
    if want not in (None, "feed"):
        return worst

    if not os.path.exists(path):
        print("MISSING feed: latest.json has never been published")
        return worst if args.report_only else max(worst, 2)
    try:
        with open(path, encoding="utf-8") as source:
            doc = json.load(source)
    except (OSError, ValueError) as e:
        print(f"UNREADABLE feed: {e}")
        return max(worst, 2)

    stamp = doc.get("updated") if isinstance(doc, dict) else None
    if not isinstance(stamp, str) or not stamp:
        print("UNREADABLE feed: no timestamp")
        return max(worst, 2)
    try:
        when = datetime.fromisoformat(stamp)
    except ValueError:
        print(f"UNREADABLE feed: cannot parse timestamp {stamp!r}")
        return max(worst, 2)
    if when.tzinfo is None:
        print("UNREADABLE feed: observation time lacks a time zone")
        return max(worst, 2)

    age = (datetime.now(timezone.utc) - when).total_seconds() / 3600
    values = doc.get("pollutants")
    pollutants = sum(isinstance(cities, dict) and any(map(reading, cities.values()))
                     for cities in values.values()) if isinstance(values, dict) else 0
    stations = doc.get("stations", "?")
    summary = (f"age {age:.1f}h, {stations} monitors, {pollutants} pollutants, "
               f"updated {stamp}")

    if args.report_only:
        # Called where the answer is not this script's to give. Saying FRESH
        # under a threshold picked to never trigger is worse than saying nothing.
        print(f"feed: {summary}")
        return worst
    if age < -0.25 or not pollutants or type(stations) is not int or stations <= 0:
        print(f"UNREADABLE feed: {summary}")
        return max(worst, 2)
    if age > args.max_age_hours:
        print(f"STALE feed: {summary}")
        return max(worst, 1)
    print(f"FRESH feed: {summary}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
