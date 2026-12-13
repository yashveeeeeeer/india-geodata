#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""Look up datasets in the live India Geodata catalogue.

    catalog.py list [WORD ...]           one line per dataset matching every word
    catalog.py show NAME [--match TEXT]  details and download links for one dataset
    catalog.py editions {AC,PC}          constituency boundary editions
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is missing. Install it, or run: uv run scripts/catalog.py ...")

REPO = "https://github.com/yashveeeeeeer/india-geodata"
RELEASE_API = "https://api.github.com/repos/yashveeeeeeer/india-geodata/releases/tags"
RAW_DATA = "https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/main/docs/_data"

# Some datasets have over 200 files. Use --match to see beyond this.
MAX_FILES_SHOWN = 40


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode("utf-8")


def unlisted_release_files(dataset):
    """Return release files that the dataset's catalogue entry leaves out.

    Several entries, including districts, states and pincodes, omit files that
    are in their GitHub release, so the catalogue alone is not a full list.
    """
    tag = dataset["release_tag"]
    if not tag:
        return []

    try:
        assets = json.loads(fetch(f"{RELEASE_API}/{tag}"))["assets"]
    except urllib.error.URLError as error:
        print(f"Could not check release {tag} ({error}). The file list may be incomplete.")
        return []

    listed_urls = {file["download_url"] for file in dataset["files"]}
    return [
        {
            "name": asset["name"],
            "format": "",
            "size": f"{asset['size'] / 1e6:.1f} MB",
            "description": f"Not in the catalogue entry; found in release {tag}",
            "download_url": asset["browser_download_url"],
        }
        for asset in assets
        if asset["browser_download_url"] not in listed_urls
    ]


def list_datasets(datasets, words):
    for dataset in datasets:
        searchable = " ".join(
            str(dataset[field])
            for field in ("name", "title", "description", "category", "level")
        ).lower()

        if all(word.lower() in searchable for word in words):
            print(
                dataset["name"],
                dataset["title"],
                f"level: {dataset['level']}",
                f"period: {dataset['coverage'].get('temporal', 'not stated')}",
                sep=" | ",
            )


def show_dataset(datasets, name, match):
    dataset = next((d for d in datasets if d["name"] == name), None)
    if dataset is None:
        sys.exit(f"No dataset named {name!r}. Run 'list' to see the names.")

    print(f"# {dataset['title']}\n\n{dataset['description']}\n")
    print(f"Period: {dataset['coverage'].get('temporal', 'not stated')}")
    print(f"Licence: {dataset['license_id']} {dataset.get('license_url', '')}")
    print(f"README and caveats: {REPO}/tree/main/{dataset['url']}")

    # These fields exist only for some datasets.
    for field in ("terms_summary", "citation", "limitations", "external_url"):
        if dataset.get(field):
            print(f"{field}: {dataset[field]}")

    print("\nSources:")
    for source in dataset["sources"]:
        print(f"- {source['name']}: {source['url']}")

    all_files = dataset["files"] + unlisted_release_files(dataset)
    files = [
        file
        for file in all_files
        if match.lower() in f"{file['name']} {file['format']}".lower()
    ]
    print(f"\nFiles ({len(files)} of {len(all_files)}):")
    for file in files[:MAX_FILES_SHOWN]:
        print(f"- {file['name']} | {file['size'] or 'size not stated'}")
        if file.get("description"):
            print(f"  {file['description']}")
        print(f"  {file['download_url']}")

    if len(files) > MAX_FILES_SHOWN:
        print(f"... {len(files) - MAX_FILES_SHOWN} more. Narrow with --match TEXT.")


def list_editions(level):
    for edition in json.loads(fetch(f"{RAW_DATA}/electoral_editions.json"))["editions"]:
        if edition["level"] != level:
            continue

        print(f"\n# {edition['label']} ({edition['region']})")
        print(f"Vintage: {edition['vintage']}")
        print(f"Caution: {edition['caution']}")
        print(f"Licence: {edition['license']}")
        for download in edition["downloads"]:
            print(f"- {download['format']}: {download['url']}")


parser = argparse.ArgumentParser(
    description=__doc__,
    formatter_class=argparse.RawDescriptionHelpFormatter,
)
commands = parser.add_subparsers(dest="command", required=True)

list_parser = commands.add_parser("list")
list_parser.add_argument("words", nargs="*")

show_parser = commands.add_parser("show")
show_parser.add_argument("name")
show_parser.add_argument("--match", default="")

editions_parser = commands.add_parser("editions")
editions_parser.add_argument("level", choices=["AC", "PC"])

args = parser.parse_args()

if args.command == "editions":
    list_editions(args.level)
else:
    catalogue = yaml.safe_load(fetch(f"{RAW_DATA}/catalog.yml"))
    if args.command == "list":
        list_datasets(catalogue, args.words)
    else:
        show_dataset(catalogue, args.name, args.match)
