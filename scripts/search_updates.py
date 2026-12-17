"""Date significant page edits and notify IndexNow only after a successful Pages deploy."""

from datetime import date, timezone, datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

BASE = "https://yashveeeeeeer.github.io/india-geodata/"
STATE = "search-state.json"
# A public verification file scoped to the Pages project, never a login credential.
KEY = "2fb4b70e97724a96a467f793abbcb7dc"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def paths_only(paths):
    if not isinstance(paths, list) or len(paths) > 10000 or any(
            not isinstance(p, str) or not re.fullmatch(r"(?:[a-z0-9_-]+/)*(?:[a-z0-9_-]+\.html)?", p)
            for p in paths):
        raise ValueError("Expected project-relative HTML paths")
    return sorted(set(paths))


def fingerprint(html):
    # Ignore global navigation, asset revisions, analytics and build timestamps.
    parts = re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>|'
                       r'<script type="application/ld\+json">.*?</script>|<main\b[^>]*>.*?</main>',
                       html, re.S)
    if not any(s.startswith("<main") for s in parts):
        raise ValueError("Missing main content")
    content = re.sub(r'\?v=[a-f0-9]+(?=")', '', "\n".join(parts))
    return hashlib.sha256(content.encode()).hexdigest()


def prepare(site, previous, today):
    """An unavailable history establishes a baseline without inventing changes."""
    manifest = site / "sitemap.xml"
    sitemap = ET.parse(manifest)
    current = {}
    changes = []
    for entry in sitemap.getroot():
        url = entry.findtext("{*}loc")
        if not url.startswith(BASE):
            raise ValueError(url)
        path, = paths_only([url.removeprefix(BASE)])
        target = site / (path + "index.html" if url.endswith("/") else path)
        html = target.read_text(encoding="utf-8")
        digest = fingerprint(html)
        old = (previous or {}).get(path, {})
        changed = previous is not None and old.get("digest") != digest
        # Only announce the catalogue and dataset pages on the first rollout.
        if previous == {} and path and 'id="dataset-details"' not in html:
            changed = False
        if changed:
            changes.append(path)
        last = today if changed else old.get("modified")
        current[path] = {"digest": digest}
        for existing in entry.findall("{*}lastmod"):
            entry.remove(existing)
        if last and date.fromisoformat(last) <= date.fromisoformat(today):
            current[path]["modified"] = last
            ET.SubElement(entry, "{" + NS + "}lastmod").text = last
    if previous:
        changes.extend(previous.keys() - current.keys())
    ET.register_namespace("", NS)
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    sitemap.write(manifest, encoding="utf-8", xml_declaration=True)
    (site / STATE).write_text(json.dumps(current, sort_keys=True) + "\n", encoding="utf-8")
    (site / (KEY + ".txt")).write_text(KEY, encoding="ascii")
    return paths_only(changes)


def history():
    try:
        with urlopen(Request(BASE + STATE, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
            state = json.load(response)
            paths_only(list(state.keys()))
            if not all(isinstance(v, dict) and isinstance(v.get("digest"), str) for v in state.values()):
                raise ValueError("Malformed page history")
            return state
    except HTTPError as error:
        if error.code == 404:
            return {}
        print(f"::warning::Cannot read page history ({error.code}). Skipping notifications.")
    except (OSError, ValueError, AttributeError) as error:
        print(f"::warning::Cannot read page history ({error}). Skipping notifications.")
    return None


def notify(changes):
    urls = [BASE + path for path in paths_only(changes)]
    if not urls:
        print("No changed URLs to announce")
        return
    payload = {"host": urlsplit(BASE).hostname, "key": KEY, "keyLocation": BASE + KEY + ".txt",
               "urlList": urls}
    with urlopen(Request("https://api.indexnow.org/indexnow", data=json.dumps(payload).encode(),
                         headers={"Content-Type": "application/json; charset=utf-8"}), timeout=30) as response:
        print(f"IndexNow received {len(urls)} URLs (HTTP {response.status})")


if __name__ == "__main__":
    if sys.argv[1:] == ["--notify"]:
        notify(json.loads(os.environ["CHANGED_PATHS"]))
    elif len(sys.argv) == 2:
        changes = prepare(Path(sys.argv[1]), history(), datetime.now(timezone.utc).date().isoformat())
        print(f"Found {len(changes)} changed URLs")
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                print("paths=" + json.dumps(changes), file=output)
    else:
        sys.exit("Pass the built site directory or --notify")
