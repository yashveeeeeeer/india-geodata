"""Catalogue checks for original reports alongside release assets."""
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("catalog", ROOT / "scripts/generate-catalog.py")
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class PublisherDownloadTest(unittest.TestCase):
    def files(self, **changes):
        source = dict(filename="raw-table.xlsx", size_bytes=100, sha256="a" * 64,
                      source_url="https://example.org/source%20table.xlsx",
                      storage="publisher", derived=False)
        source.update(changes)
        clean = dict(filename="cleaned-table.csv", size_bytes=25, storage="release")
        return catalog.build_file_list({"storage": {"release_tag": "edition"},
                                        "files": [source, clean]}, ".", "data/test")

    def test_mixed_storage(self):
        source, clean = self.files()
        self.assertEqual(source["download_url"], "https://example.org/source%20table.xlsx")
        self.assertTrue(clean["download_url"].endswith("/edition/cleaned-table.csv"))

    def test_originals_only(self):
        for bad in ({"filename": "cleaned-data.zip"}, {"sha256": ""}, {"derived": True},
                    {"source_url": "http://example.org/x"}, {"source_url": 'https://example.org/"x'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.files(**bad)
