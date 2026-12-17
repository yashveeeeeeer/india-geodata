"""Check canonical pages, HTML paths, download destinations and the final sitemap."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

import yaml


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.canonical = []
        self.anchors = []
        self.ids = []
        self.ignore = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("template", "noscript"):
            self.ignore += 1
        if self.ignore:
            return
        if tag == "a" and attrs.get("href"):
            self.anchors.append(attrs["href"])
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href"))

    def handle_endtag(self, tag):
        if tag in ("template", "noscript"):
            self.ignore -= 1


def schema(html, kind):
    values = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    results = [obj for s in values if (obj := json.loads(s)).get("@type") == kind]
    if len(results) != 1:
        raise ValueError(f"Expected one {kind}, found {len(results)}")
    return results[0]


def check(index, catalog):
    site = index.parent
    home = index.read_text(encoding="utf-8")
    data = schema(home, "DataCatalog")
    base = data["url"]
    # Strip indentation within the catalogue only. Preserve text and script contents.
    before, marker, catalog_html = home.partition('<div id="datasetList">')
    body, end, after = catalog_html.partition('</section>')
    if not marker or not end:
        raise ValueError("Missing catalogue section")
    home = before + marker + re.sub(r"(?m)^[ \t]+(?=<|$)", "", body) + end + after
    index.write_text(home, encoding="utf-8", newline="\n")
    if index.stat().st_size > 500_000:
        print("::warning::Review homepage size above 500 KB")
    manifest = site / "sitemap.xml"
    root = ET.parse(manifest).getroot()
    urls, links, schemas = set(), {}, {}
    titles = set()
    for node in list(root):
        url = node.findtext("{*}loc")
        if not url.startswith(base) or url in urls or "#" in url or ".." in url.split("/"):
            raise ValueError(f"Invalid sitemap entry {url}")
        path = url.removeprefix(base)
        if re.fullmatch(r"google[a-f0-9]+\.html|assets/vendor/", path):
            root.remove(node)  # Keep verification and attribution files on the host.
            continue
        page = site / (path + "index.html" if url.endswith("/") else path)
        html = page.read_text(encoding="utf-8")
        if page.stat().st_size >= 2_000_000:
            raise ValueError(f"Review HTML crawl size for {url}")
        if page.stat().st_size > 1_500_000:
            print(f"::warning::Large HTML page {url}")
        parsed = Links(html)
        if parsed.canonical != [url]:
            raise ValueError(f"Canonical mismatch for {url}: {parsed.canonical}")
        urls.add(url)
        links[url] = {urljoin(url, x).partition("#")[0] for x in parsed.anchors}
        title = re.search(r"<title>(.+?)</title>", html, re.S)
        if not title or title[1] in titles or len(re.findall(r"<h1(?:>|\s)", html)) != 1:
            raise ValueError(f"Missing or duplicate title or invalid primary heading on {url}")
        titles.add(title[1])
        if "dataset-details" in parsed.ids:
            schemas[url] = schema(html, "Dataset")
    reached = {base}
    while True:
        previous = len(reached)
        reached |= set().union(*(links[u] for u in reached)) & urls
        if len(reached) == previous:
            break
    if reached != urls:
        raise ValueError(f"No HTML link path from home: {urls - reached}")

    raw = (site / "assets/js/catalog-files.js").read_text(encoding="utf-8")
    cards = json.loads(raw.strip().removeprefix("window.indiaGeodataFiles=").removesuffix(";"))
    names = {item["name"] for item in catalog}
    if set(cards) != names or len(names) != len(catalog):
        raise ValueError("Missing or duplicate catalogue records")
    expected_ids, count = [], 0
    for item in catalog:
        name = item["name"]
        record = json.loads((site / "datasets" / f"{name}.json").read_bytes())
        url = record["landing_page"]
        expected_ids.append(url + "#dataset")
        if url not in links[base] or url not in schemas or f'id="{name}"' not in home:
            raise ValueError(f"Missing page, direct link or legacy anchor for {name}")
        obj = schemas[url]
        if (obj["url"], obj["@id"], obj["identifier"]) != (url, url + "#dataset", name):
            raise ValueError(f"Incorrect dataset identity at {url}")
        if base + "datasets/" + name + ".json" not in links[url]:
            raise ValueError(f"Missing JSON record link at {url}")
        if item.get("guide_url") and urljoin(base, item["guide_url"].lstrip("/")).split("#")[0] not in links[base]:
            raise ValueError(f"Missing guide link for {name}")
        files = [(f["download_url"].replace(" ", "%20"), f["format"]) for f in item["files"]]
        bundles = [(b["url"], b["format"]) for b in record.get("bundles", [])]
        actual = []
        for file in obj.get("distribution", []):
            link = file["contentUrl"]
            if file["@type"] != "DataDownload" or "/releases/tag/" in urlsplit(link).path:
                raise ValueError(f"Invalid download for {name}: {link}")
            actual.append((link, file["encodingFormat"]))
        if actual != bundles + files or any(link not in links[url] for link, _ in actual):
            raise ValueError(f"HTML or structured file URLs or formats differ for {name}")
        if record.get("external_url") and record["external_url"] not in links[url]:
            raise ValueError(f"Missing provider for {name}")
        rows = [[f["name"], f["format"], f["size"], f["download_url"].replace(" ", "%20")]
                for f in item["files"] if name != "urban-overture-places"
                or f["name"] in ("places-counts.csv", "places-pmtiles.zip")]
        if cards[name] != rows:
            raise ValueError(f"Catalogue file selection changed for {name}")
        count += len(files)
    if len(schemas) != len(names) or Counter(expected_ids) != Counter(d["@id"] for d in data["dataset"]):
        raise ValueError("Missing or duplicate DataCatalog references")
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    ET.ElementTree(root).write(manifest, encoding="utf-8", xml_declaration=True)
    print(f"Checked {count} downloads, {len(schemas)} datasets and {len(reached)} reachable pages")


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "docs/_data/catalog.yml"
    check(Path(sys.argv[1]), yaml.safe_load(source.read_bytes()))
