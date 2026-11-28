"""Fetch anonymous GLIMS RGI 7.0 and USGS catalog responses for a dated build."""
import argparse
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

GLIMS = "https://www.glims.org/geoserver/ows"
USGS = "https://earthquake.usgs.gov/fdsnws/event/1/"
REGIONS = {13: "central_asia", 14: "south_asia_west", 15: "south_asia_east"}
# Broad extraction envelope; the build applies the repository's country outline.
BBOX = (68, 6, 98, 38)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fetch(url, cache):
    """Cache original response bytes and their retrieval metadata together."""
    key = hashlib.sha256(url.encode()).hexdigest()
    path = cache / (key + ".json")
    meta = cache / (key + ".meta.json")
    if path.exists() and meta.exists():
        info = json.loads(meta.read_text(encoding="utf-8"))
        raw = path.read_bytes()
        assert info["url"] == url and info["sha256"] == hashlib.sha256(raw).hexdigest()
        return json.loads(raw), info
    for attempt in range(4):
        try:
            request = Request(url, headers={"User-Agent": "India-Geodata-source-check/1.0"})
            with urlopen(request, timeout=55) as response:
                raw = response.read()
                assert "earthdata.nasa.gov" not in response.url, "Login required"
            data = json.loads(raw)
            info = {"url": url, "file": path.name, "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat()}
            path.write_bytes(raw)
            write_json(meta, info)
            return data, info
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def glaciers(cache):
    records = []
    for code, region in REGIONS.items():
        params = {"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                  "typeNames": f"GLIMS:RGI2000-v7.0-G-{code}_{region}_epsg3857",
                  "outputFormat": "application/json", "srsName": "EPSG:3857",
                  "bbox": ",".join(map(str, BBOX)) + ",EPSG:4326",
                  "sortBy": "rgi_id", "count": 2000}
        def page(start):
            return fetch(GLIMS + "?" + urlencode({**params, "startIndex": start}), cache)
        first, _ = page(0)
        total, seen = int(first["numberMatched"]), set()
        # Fixed, sorted RGI inventory pages can be retrieved independently.
        with ThreadPoolExecutor(max_workers=3) as pool:
            for data, info in pool.map(page, range(0, max(total, 1), 2000)):
                assert int(data["numberMatched"]) == total, "WFS count changed during download"
                batch = data["features"]
                assert len(batch) == int(data["numberReturned"])
                assert batch or total == 0, "WFS returned an incomplete page"
                ids = [f["properties"]["rgi_id"] for f in batch]
                assert ids == sorted(ids) and len(set(ids)) == len(ids)
                assert not seen.intersection(ids), "WFS repeated IDs across pages"
                seen.update(ids)
                records.append({**info, "kind": "glaciers", "region": code,
                                "count": len(batch), "region_bbox_count": total})
                print(f"RGI region {code}: {len(seen)}/{total}", flush=True)
        assert len(seen) == total
    return records


def earthquakes(cache, end):
    records = []
    start = datetime(1900, 1, 1, tzinfo=timezone.utc)
    while start < end:
        stop = min(datetime(start.year + 5, 1, 1, tzinfo=timezone.utc), end)
        params = {"format": "geojson", "starttime": start.isoformat(),
                  "endtime": (stop - timedelta(milliseconds=1)).isoformat(),
                  "minlongitude": BBOX[0], "minlatitude": BBOX[1],
                  "maxlongitude": BBOX[2], "maxlatitude": BBOX[3],
                  "eventtype": "earthquake"}
        counts, count_info = fetch(USGS + "count?" + urlencode(params), cache)
        expected = int(counts["count"])
        assert expected < 20000, "Split this time window to avoid the USGS result limit"
        data, info = fetch(USGS + "query?" + urlencode({**params, "orderby": "time-asc", "limit": 20000}), cache)
        assert data["type"] == "FeatureCollection"
        assert len(data["features"]) == expected
        if "count" in data["metadata"]:
            assert data["metadata"]["count"] == expected
        ids = [f["id"] for f in data["features"]]
        assert len(set(ids)) == len(ids)
        records.append({**info, "kind": "earthquakes", "count": expected,
                        "start_inclusive": start.isoformat(), "end_exclusive": stop.isoformat(),
                        "count_response": count_info})
        print(f"USGS {start.year}: {expected} events", flush=True)
        start = stop
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--snapshot-date", required=True)
    parser.add_argument("--earthquake-end", required=True, help="Exclusive UTC cutoff, ISO 8601")
    args = parser.parse_args()
    end = datetime.fromisoformat(args.earthquake_end.replace("Z", "+00:00"))
    assert end.tzinfo is not None and end <= datetime.now(timezone.utc)
    args.output.mkdir(parents=True, exist_ok=True)
    records = earthquakes(args.output, end) + glaciers(args.output)
    manifest = {"snapshot_date": args.snapshot_date, "earthquake_end_exclusive": end.isoformat(),
                "glacier_source_crs": "EPSG:3857",
                "bbox": BBOX, "sources": records}
    target = args.output / "sources.json"
    if target.exists():
        assert json.loads(target.read_text(encoding="utf-8")) == manifest, "Do not overwrite an existing snapshot"
    write_json(target, manifest)


if __name__ == "__main__":
    main()
