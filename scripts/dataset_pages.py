"""Create the catalogue's human and machine views before the Pages build."""
from pathlib import Path
import json
import re

import yaml

if __package__:
    from .llm_guide import DATA, DOCS, records
else:
    from llm_guide import DATA, DOCS, records


def encode(value):
    # Data may contain HTML. Protect both inline script and Liquid output.
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def structured(record, title, base):
    """Describe this published edition and credit its underlying sources separately."""
    page = record["landing_page"]
    period = record["coverage"]["temporal"]
    source_records = []
    for source in record["sources"]:
        credit = {"@type": "CreativeWork", "name": source["name"]}
        if source.get("url"):
            credit["url"] = source["url"]
        if source.get("authority"):
            credit["creditText"] = source["authority"]
        source_records.append(credit)
    dataset = {
        "@context": "https://schema.org", "@type": "Dataset",
        "@id": page + "#dataset", "url": page, "identifier": record["name"],
        "name": title, "description": record["description"],
        "includedInDataCatalog": {"@type": "DataCatalog", "@id": base + "#catalog",
                                  "name": "India Geodata", "url": base},
        "spatialCoverage": {"@type": "Place", "name": record["coverage"]["spatial"]},
        "isBasedOn": source_records,
    }
    # A hosting agency or directory is not necessarily the author of a layer.
    if record.get("external_url"):
        dataset["provider"] = {"@type": "Organization", "name": record["sources"][0]["name"],
                               "url": record["external_url"]}
    else:
        dataset["publisher"] = {"@type": "Project", "name": "India Geodata", "url": base}
    if author := record.get("creator"):
        dataset["creator"] = author
    if record.get("citation"):
        dataset["citation"] = record["citation"]
    if re.fullmatch(r"\d{4}(?:-\d{2}-\d{2})?", period):
        dataset["temporalCoverage"] = period
    elif re.fullmatch(r"\d{4}[-–/]\d{4}", period):
        dataset["temporalCoverage"] = period[:4] + "/" + period[-4:]
    terms = record["license"]
    if terms.get("url") and not re.search(r" / |multiple|varies|per |specific|unverified|source terms",
                                          terms["id"], re.I):
        dataset["license"] = terms["url"]
    files = []
    for file in [*record.get("bundles", []), *record["files"]]:
        item = {"@type": "DataDownload", "name": file.get("name") or file.get("edition"),
                "contentUrl": file.get("download_url") or file["url"], "encodingFormat": file["format"]}
        if file.get("size"):
            item["contentSize"] = file["size"]
        if file.get("terms_url"):
            item["license"] = file["terms_url"]
        if record["name"] == "admin-districts":
            filename = file.get("name", "")
            if "census-" in filename or file.get("edition") in ("Census 2001", "Census 2011"):
                item["license"] = "https://creativecommons.org/licenses/by/2.5/in/"
            elif filename.removeprefix("cleaned-").startswith(("LGD_", "SOI_", "bhuvan_")):
                item["license"] = "https://creativecommons.org/publicdomain/zero/1.0/"
        if file.get("sha256"):
            item["sha256"] = file["sha256"]
        files.append(item)
    if files:
        dataset["distribution"] = files
    return dataset


def generate():
    config = yaml.safe_load((DOCS / "_config.yml").read_bytes())
    base = config["url"] + config["baseurl"] + "/"
    items = records()
    notes = yaml.safe_load((DATA / "dataset_notes.yml").read_bytes())
    subjects = {s["id"]: s["label"] for s in json.loads((DATA / "subjects.json").read_bytes())}
    catalog = {x["name"]: x for x in yaml.safe_load((DATA / "catalog.yml").read_bytes())}
    if notes.keys() - items.keys():
        raise ValueError(f"Unknown dataset notes: {notes.keys() - items.keys()}")
    routes, index, cards, references = {}, {}, {}, []
    for name, record in items.items():
        page = record["landing_page"]
        route = "/" + page.removeprefix(base)
        if not page.startswith(base) or not re.fullmatch(r"/(?:[a-z0-9_-]+/)+", route) or route in routes:
            raise ValueError(f"Invalid or shared dataset route {page}")
        routes[route] = name
        note = notes.get(name, {})
        title = note.get("title", record["title"])
        by_name = {file["name"]: file for file in record["files"]}
        picks = [{"url": by_name[filename]["download_url"], "label": label}
                 for filename, label in note.get("picks", [])]
        related = [{"title": items[key]["title"], "url": items[key]["landing_page"]}
                   for key in note.get("related", [])]
        if isinstance(record.get("limitations"), str):
            record["limitations"] = [record["limitations"]]
        source_names = list(dict.fromkeys(s.get("authority") or s["name"] for s in record["sources"]))
        citation = record.get("citation") or ", ".join(source_names)
        editorial = note.get("creator")
        if editorial:
            record["creator"] = editorial
        references.append({"@id": page + "#dataset"})
        index[name] = {
            "route": route, "title": title, "subject": subjects[record["category"]],
            "record": record, "aliases": note.get("aliases", []), "picks": picks, "related": related,
            "advice": note.get("advice"), "catalog": {k: v for k, v in catalog[name].items() if k in ("url", "license_id", "license_url", "terms_summary", "guide_label", "formats")},
            "cite": f"{citation.rstrip('.')}. {title}. {record['coverage']['temporal']}. India Geodata. {page}",
            "schema": encode(structured(record, title, base)),
        }
        # The homepage preserves its fast local accordion without repeating the full
        # HTML tables and schema. File URLs are literal, never reconstructed in JS.
        cards[name] = [[f["name"], f["format"], f["size"], f["download_url"]]
                       for f in record["files"] if name != "urban-overture-places"
                       or f["name"] in ("places-counts.csv", "places-pmtiles.zip")]
        if route == f"/datasets/{name}/":
            target = DOCS / "datasets" / name / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            headline = title if re.search(r"\bIndia(n)?\b", title) else title + " in India"
            header = {"layout": "default", "title": headline,
                      "description": record["description"], "permalink": route}
            target.write_text("---\n" + yaml.safe_dump(header, allow_unicode=True) + "---\n",
                              encoding="utf-8", newline="\n")
    data = {"routes": routes, "entries": index, "catalog": encode({
        "@context": "https://schema.org", "@type": "DataCatalog", "@id": base + "#catalog",
        "name": "India Geodata", "url": base, "description": config["description"],
        "creator": {"@type": "Person", "name": config["author"]["name"]}, "dataset": references})}
    (DATA / "discovery.json").write_text(encode(data) + "\n", encoding="utf-8", newline="\n")
    (DOCS / "assets/js/catalog-files.js").write_text(
        "window.indiaGeodataFiles=" + encode(cards) + ";\n", encoding="utf-8", newline="\n")
    print(f"Prepared {len(routes)} dataset pages and {sum(map(len, cards.values()))} catalogue downloads")


if __name__ == "__main__":
    generate()
