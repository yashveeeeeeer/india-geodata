"""Fetch only required members of dated, anonymous Geofabrik ZIP archives."""
import argparse
import concurrent.futures
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from pathlib import Path


def request(url, start=None, size=None):
    headers = {"User-Agent": "India-Geodata source download"}
    if start is not None:
        headers["Range"] = f"bytes={start}-{start + size - 1}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45) as response:
                if start is not None:
                    assert response.status == 206, "Server did not honor byte range"
                    assert response.headers["Content-Range"].startswith(f"bytes {start}-")
                data = response.read()
                if size is not None:
                    assert len(data) == size, "Incomplete byte range"
                return data, dict(response.headers)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


class RemoteZip(io.RawIOBase):
    def __init__(self, url):
        self.url, self.position = url, 0
        _, headers = request(url, 0, 1)
        self.size = int(headers["Content-Range"].split("/")[-1])
        self.headers = headers

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        return self.position

    def tell(self):
        return self.position

    def read(self, size=-1):
        if size < 0:
            size = self.size - self.position
        if not size:
            return b""
        chunks = []
        while size:
            amount = min(size, 4 * 1024 * 1024)
            data, _ = request(self.url, self.position, amount)
            chunks.append(data)
            self.position += len(data)
            size -= len(data)
        return b"".join(chunks)


def acquire(job):
    date, source, cache = job
    target = cache / date / source["zone"]
    target.mkdir(parents=True, exist_ok=True)
    complete = target / "source.json"
    if complete.exists():
        record = json.loads(complete.read_text(encoding="utf-8"))
        if record["url"] == source["url"] and all(
            (target / f["name"]).exists()
            and hashlib.sha256((target / f["name"]).read_bytes()).hexdigest() == f["sha256"]
            for f in record["members"]
        ):
            print(f"Cached {date} {source['zone']}", flush=True)
            return record
    remote = RemoteZip(source["url"])
    record = dict(source, snapshot_date=date, archive_bytes=remote.size, members=[])
    with zipfile.ZipFile(remote) as archive:
        for layer in ("pois", "landuse"):
            stem = f"gis_osm_{layer}_a_free_1"
            for extension in ("shp", "shx", "dbf", "prj", "cpg"):
                name = f"{stem}.{extension}"
                if extension == "cpg" and name not in archive.namelist():
                    continue
                content = archive.read(name)  # also verifies the member CRC
                (target / name).write_bytes(content)
                record["members"].append({"name": name, "bytes": len(content),
                    "sha256": hashlib.sha256(content).hexdigest(), "crc32": archive.getinfo(name).CRC})
    complete.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched {date} {source['zone']}", flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    jobs = [(edition["date"], source, args.cache) for edition in manifest["editions"] for source in edition["archives"]]
    assert len({(date, s["zone"]) for date, s, _ in jobs}) == len(jobs)
    assert all("latest" not in s["url"] for _, s, _ in jobs), "Use immutable dated source URLs"
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(acquire, jobs))
    (args.cache / "sources-verified.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
