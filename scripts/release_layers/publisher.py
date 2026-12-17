"""Download the official files in a release's raw-sources.csv and verify each edition."""
import argparse
import csv
import hashlib
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen


def fetch(manifest, folder):
    folder.mkdir(parents=True, exist_ok=True)
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            name, url = item["filename"], item["url"]
            if not name.startswith("raw-") or Path(name).name != name or ":" in name:
                raise ValueError(name)
            if urlsplit(url).scheme != "https":
                raise ValueError(url)
            path = folder / name
            if path.exists():
                data = path.read_bytes()
            else:
                with urlopen(url, timeout=120) as response:
                    data = response.read()
            if len(data) != int(item["size_bytes"]) or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(f"Unexpected edition of {name} from {url}")
            if not path.exists():
                with path.open("xb") as output:
                    output.write(data)
            print(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    fetch(args.manifest, args.folder)
