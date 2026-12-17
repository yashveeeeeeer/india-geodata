import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import yaml

from scripts import llm_guide as guide


class GuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = guide.records()

    def test_guide_requires_one_entry_per_dataset(self):
        base = "https://example.org/india-geodata/"
        title = "# India Geodata\n\n> Summary\n\n## Water\n\n"
        row = f"- [River water quality]({base}datasets/water.json)\n"
        guide.check_guide(title + row, base, {"water"})
        for text, names, error in [
            (title + row, {"water", "new"}, "Missing.*new"),
            (title + row + row, {"water"}, "Duplicate"),
            (title + row, set(), "unknown.*water"),
            (title + row.replace("water.json", "../water.json"), {"water"}, "Invalid"),
            (title + row.replace("River water quality", " "), {"water"}, "Invalid"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                guide.check_guide(text, base, names)

    def test_coverage_and_files_match_sources(self):
        catalog = yaml.safe_load((guide.DATA / "catalog.yml").read_bytes())
        for item in catalog:
            record = self.records[item["name"]]
            folder = guide.ROOT / item["url"]
            source = json.loads((folder / "metadata.json").read_bytes())
            for field in ("coverage", "sources", "license", "limitations", "join_guidance"):
                self.assertEqual(record.get(field), source.get(field), item["name"])
            readmes = [p.name for p in folder.iterdir() if p.name.lower() == "readme.md"]
            self.assertEqual("readme_url" in record, bool(readmes))
            if readmes:
                self.assertIn(record["readme_url"].split("/")[-1], readmes)
            self.assertEqual([f["download_url"] for f in record["files"]],
                             [f["download_url"].replace(" ", "%20") for f in item["files"]])
            if source["storage"] == "external":
                self.assertEqual(record["external_url"], source["external_url"])
                self.assertFalse(record["files"])

    def test_dataset_requests_use_this_repository_and_public_template(self):
        text = (guide.DOCS / "llms.txt").read_text(encoding="utf-8")
        project = "https://github.com/yashveeeeeeer/india-geodata"
        template = guide.ROOT / ".github/ISSUE_TEMPLATE/data_request.md"
        self.assertIn(f"({project}/issues/new?template={template.name})", text)
        self.assertIn(f"({project}/issues?q=is%3Aissue)", text)
        self.assertIn(f"({project}/pulls)", text)
        _, header, body = template.read_text(encoding="utf-8").split("---", 2)
        self.assertIn(yaml.safe_load(header)["title"], text)
        self.assertIn("Project and intended use", body)
        self.assertIn("Gap in the catalogue", body)
        self.assertIn("This issue is public", body)

    def test_shared_release_and_withdrawn_assets(self):
        item = {"name": "wards", "files": [
            {"storage": "release", "name": "wards.parquet", "download_url": "https://example.org/file"}
        ]}
        self.assertEqual(guide.downloads(item, {"storage": {"release_layers": ["wards"]}}),
                         item["files"])
        for rules in [{"release_layers": ["slums"]}, {"archive_only": ["wards.parquet"]}]:
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                guide.downloads(item, {"storage": rules})
        item["files"][0]["name"] = "wards.parquet.damaged"
        with self.assertRaises(ValueError):
            guide.downloads(item, {"storage": "release"})

    def test_edition_and_format_cautions(self):
        districts = self.records["admin-districts"]
        self.assertEqual({f["id"] for f in districts["bundles"]}, {"census-2001", "census-2011"})
        for f in districts["bundles"]:
            self.assertIn("/india-geodata/downloads/files/", f["url"])
            self.assertEqual(len(f["sha256"]), 64)
        roads = self.records["infra-pmgsy-roads"]
        self.assertTrue(any("Proposed roads" in f["layer"] for f in roads["files"]))
        with (guide.DATA / "format_counts.csv").open(encoding="utf-8", newline="") as stream:
            expected = list(csv.DictReader(stream))
        found = [row for r in self.records.values() for row in r.get("format_counts", [])]
        self.assertCountEqual(found, expected)
        self.assertTrue(any("license" in f for f in self.records["env-landuse"]["files"]))

    def test_pages_requires_plain_text_and_home_only(self):
        with TemporaryDirectory() as folder:
            site = Path(folder)
            link = '<a href="/india-geodata/llms.txt">LLM guide</a>'
            (site / "index.html").write_text(f"<footer>{link}</footer>")
            (site / "about.html").write_text("About")
            (site / "llms.txt").write_bytes((guide.DOCS / "llms.txt").read_bytes())
            guide.check_site(site, {})
            (site / "about.html").write_text(link)
            with self.assertRaisesRegex(ValueError, "Home only"):
                guide.check_site(site, {})
            (site / "llms.txt").write_text("<html>Wrapper</html>")
            with self.assertRaisesRegex(ValueError, "plain text"):
                guide.check_site(site, {})
