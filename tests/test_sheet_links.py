import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import verify_sheet_links as sheets


ROOT = "https://github.com/owner/maps/releases/download/"
RASTER = ROOT + "tiles/a.tif"
SCAN = ROOT + "scans/a.pdf"


class SheetLinks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.lookup = Path(directory.name) / "lookup.csv"

    def write(self, rows, column="scan_url"):
        self.lookup.write_text(f"item_id,raster_url,{column}\n" + rows, encoding="utf-8")

    @patch.object(sheets, "published_urls")
    def test_same_scan_can_supply_two_editions(self, fetch):
        second = ROOT + "tiles/b.tif"
        self.write(f"A,{RASTER},{SCAN}\nB,{second},{SCAN}\n")
        fetch.side_effect = [{RASTER, second}, {SCAN}]
        self.assertEqual(sheets.verify([self.lookup]), (4, 3, 2))
        self.assertEqual(fetch.call_count, 2)

    @patch.object(sheets, "published_urls")
    def test_missing_original_identifies_cell(self, fetch):
        self.write(f"A,{RASTER},{SCAN}\n", "original_url")
        fetch.side_effect = [{RASTER}, set()]
        with self.assertRaisesRegex(ValueError, "lookup.csv:2 original_url"):
            sheets.verify([self.lookup])

    @patch.object(sheets, "published_urls")
    def test_reject_malformed_files_before_network_requests(self, fetch):
        for rows in ["", f"A,{RASTER},\n", f"A,{RASTER},{RASTER}\n",
                     f"A,{RASTER},{SCAN}\nA,{RASTER},{SCAN}\n",
                     f"A,{RASTER},{ROOT}../x.pdf\n", f"A,http://example.org/x,{SCAN}\n"]:
            self.write(rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                sheets.verify([self.lookup])
        self.lookup.write_text("item_id,raster_url\nA,x\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            sheets.verify([self.lookup])
        fetch.assert_not_called()

    @patch.object(sheets.subprocess, "check_output")
    def test_ignore_empty_or_unfinished_assets_and_reject_drafts(self, request):
        assets = [{"browser_download_url": RASTER, "size": 0, "state": "uploaded"},
                  {"browser_download_url": SCAN, "size": 4, "state": "starter"}]
        release = dict(draft=False, tag_name="tiles", assets=assets)
        request.return_value = json.dumps(release)
        self.assertEqual(sheets.published_urls("owner", "maps", "tiles"), set())
        request.return_value = json.dumps(dict(release, draft=True))
        with self.assertRaises(ValueError):
            sheets.published_urls("owner", "maps", "tiles")
