"""Check each rendered Dataset against its own files before publishing Pages."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

import yaml


def check(html, catalog):
    scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    blocks = [json.loads(script) for script in scripts]
    data, = (block for block in blocks if block.get("@type") == "DataCatalog")
    datasets = data["dataset"]
    by_url = {entry["url"]: entry for entry in datasets}
    if len(by_url) != len(datasets) or len(datasets) != len(catalog):
        raise ValueError("Missing or duplicate dataset URLs")

    count = 0
    for item in catalog:
        url = data["url"] + "#" + item["name"]
        expected = [(file["download_url"].replace(" ", "%20"), file["format"])
                    for file in item["files"] if file.get("download_url")]
        actual = []
        for file in by_url[url].get("distribution", []):
            link = file["contentUrl"]
            if file["@type"] != "DataDownload" or "/releases/tag/" in urlsplit(link).path:
                raise ValueError(f"Invalid download for {url}: {link}")
            actual.append((link, file["encodingFormat"]))
        if actual != expected:
            raise ValueError(f"Download URLs or formats differ for {url}")
        count += len(actual)
    print(f"Checked {count} downloads across {len(datasets)} datasets")


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "docs/_data/catalog.yml"
    check(Path(sys.argv[1]).read_text(encoding="utf-8"),
          yaml.safe_load(source.read_text(encoding="utf-8")))
