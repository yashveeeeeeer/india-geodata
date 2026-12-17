"""Check the guide offline and publish one small catalogue record per dataset."""

import argparse
import csv
import json
from pathlib import Path
import re
from urllib.parse import quote, urljoin

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA = DOCS / "_data"
REPO = "https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/main/"


def check_guide(text, base, names):
    if not text.startswith("# India Geodata\n\n> "):
        raise ValueError("Expected a title and summary in docs/llms.txt")
    seen = set()
    prefix = base + "datasets/"
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("- "):
            continue
        link = re.fullmatch(r"- \[([^\]]+)\]\(([^()\s]+)\)", line)
        if not link or not link[1].strip() or not link[2].startswith(base):
            raise ValueError(f"Invalid guide link on line {number}")
        target = link[2]
        if not target.startswith(prefix):
            path = target.removeprefix(base)
            if path.endswith("/"):
                path += "index.html"
            if ".." in Path(path).parts or not (DOCS / path).is_file():
                raise ValueError(f"Missing edition guide on line {number}: {target}")
            continue
        match = re.fullmatch(r"([a-z0-9][a-z0-9_-]*)\.json", target.removeprefix(prefix))
        if not match:
            raise ValueError(f"Invalid dataset URL on line {number}: {target}")
        name = match[1]
        if name in seen:
            raise ValueError(f"Duplicate guide entry for {name}")
        seen.add(name)
    if names != seen:
        raise ValueError(f"Update docs/llms.txt. Missing {sorted(names - seen)}, "
                         f"unknown {sorted(seen - names)}")


def downloads(item, metadata):
    """Keep the catalogue's file selection, enriched by file-specific source notes."""
    storage = metadata["storage"]
    if storage == "external":
        if item["files"] or not metadata.get("external_url"):
            raise ValueError(f"Invalid external record for {item['name']}")
        return []
    if not item["files"]:
        raise ValueError(f"No catalogue files for {item['name']}")
    rules = storage if isinstance(storage, dict) else {}
    layers = rules.get("release_layers")
    declared = {f.get("filename", f.get("name")): f for f in metadata.get("files", [])}
    if len(declared) != len(metadata.get("files", [])):
        raise ValueError(f"Ambiguous file names for {item['name']}")
    if declared and declared.keys() != {f["name"] for f in item["files"]}:
        raise ValueError(f"Refresh catalogue files for {item['name']}")
    files = []
    for file in item["files"]:
        name = file["name"]
        if name in rules.get("archive_only", []) or name.endswith(".damaged"):
            raise ValueError(f"Excluded file in {item['name']}: {name}")
        if file["storage"] == "release" and layers and name.split(".", 1)[0] not in layers:
            raise ValueError(f"Unrelated layer in {item['name']}: {name}")
        entry = {**declared.get(name, {}), **file}
        entry.pop("filename", None)
        entry["download_url"] = file["download_url"].replace(" ", "%20")
        files.append(entry)
    return files


def records():
    config = yaml.safe_load((DOCS / "_config.yml").read_bytes())
    base = config["url"] + config["baseurl"] + "/"
    sources = {}
    for path in sorted((ROOT / "data").rglob("metadata.json")):
        metadata = json.loads(path.read_bytes())
        name = metadata["name"]
        if name in sources:
            raise ValueError(f"Duplicate metadata for {name}")
        sources[name] = (path.parent, metadata)
    if not sources:
        raise ValueError("No dataset metadata found")
    check_guide((DOCS / "llms.txt").read_text(encoding="utf-8"), base, sources.keys())

    catalog = yaml.safe_load((DATA / "catalog.yml").read_bytes())
    if len(catalog) != len(sources) or {d["name"] for d in catalog} != sources.keys():
        raise ValueError("Dataset IDs differ. Refresh docs/_data/catalog.yml")
    with (DATA / "format_counts.csv").open(encoding="utf-8", newline="") as stream:
        counts = list(csv.DictReader(stream))
    grouped = json.loads((DATA / "grouped_downloads.json").read_bytes())
    groups = {g["name"]: g["files"] for g in grouped}
    result = {}
    for item in catalog:
        name = item["name"]
        folder, metadata = sources[name]
        path = folder.relative_to(ROOT).as_posix()
        fields = ("title", "description", "category", "coverage", "guide_url", "sources")
        if item["url"] != path or any(item.get(k) != metadata.get(k) for k in fields):
            raise ValueError(f"Stale catalogue entry for {name}")
        if not str(metadata["coverage"].get("temporal") or "").strip():
            raise ValueError(f"Document coverage.temporal or its uncertainty for {name}")
        record = {key: metadata[key] for key in (
            "name", "title", "description", "category", "level", "coverage", "coverage_notes",
            "row_unit", "coordinate_system", "join_guidance", "limitations", "known_issues",
            "sources", "license", "terms_summary", "citation", "last_updated", "checked_on",
            "external_url", "external_docs",
        ) if key in metadata}
        record["storage"] = item["storage"]
        record["metadata_url"] = REPO + quote(path) + "/metadata.json"
        # GitHub paths are case-sensitive even when the local checkout is not.
        for file in folder.iterdir():
            if file.name.lower() == "readme.md" and file.is_file():
                record["readme_url"] = REPO + quote(file.relative_to(ROOT).as_posix())
                break
        if item.get("guide_url"):
            record["guide_url"] = urljoin(base, item["guide_url"].lstrip("/"))
        # Keep existing standalone guides. Selector anchors identify choices on shared pages.
        guide = record.get("guide_url", "")
        record["landing_page"] = guide if guide and "#" not in guide else base + f"datasets/{name}/"
        differences = [row for row in counts if row["dataset"] == name]
        if differences:
            record["format_counts"] = differences
        record["files"] = downloads(item, metadata)
        # The road pickers annotate existing files. Census ZIPs are additional downloads.
        by_url = {f["download_url"]: f for f in record["files"]}
        for entry in groups.get(name, []):
            url = entry["url"].replace(" ", "%20")
            if url.startswith("/downloads/files/"):
                record.setdefault("bundles", []).append({**entry, "url": base + url.lstrip("/")})
            elif url in by_url:
                by_url[url].update({k: entry[k] for k in ("layer", "region", "edition", "note")})
            else:
                raise ValueError(f"Unknown grouped download for {name}: {url}")
        result[name] = record
    return result


def check_site(site, data):
    if (site / "llms.txt").read_bytes() != (DOCS / "llms.txt").read_bytes():
        raise ValueError("Pages must serve the guide as plain text")
    home = (site / "index.html").read_text(encoding="utf-8")
    footer = home.partition("<footer")[2].partition("</footer>")[0]
    if footer.count('href="/india-geodata/llms.txt">LLM guide</a>') != 1:
        raise ValueError("Expected one LLM guide link in the Home footer")
    for page in site.rglob("*.html"):
        if page != site / "index.html" and 'href="/india-geodata/llms.txt"' in page.read_text(encoding="utf-8"):
            raise ValueError(f"The LLM guide link belongs on Home only. Found it on {page}")
    for name, record in data.items():
        if json.loads((site / "datasets" / f"{name}.json").read_bytes()) != record:
            raise ValueError(f"Published record differs for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, help="Write records to this directory for Pages")
    mode.add_argument("--check-site", type=Path, help="Verify the generated Pages site")
    args = parser.parse_args()
    data = records()
    if args.check_site:
        check_site(args.check_site, data)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, record in data.items():
            (args.output / f"{name}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Checked {len(data)} datasets in docs/llms.txt")


if __name__ == "__main__":
    main()
