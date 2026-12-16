import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

import segno

from scripts.chai import check_site, generate


class ChaiTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "chai.json"

    def test_one_open_amount_destination(self):
        generate(self.output, "test.user@invalid", "Sample & Test")
        data = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(data["id"], "test.user@invalid")
        uri = urlsplit(data["uri"])
        self.assertEqual((uri.scheme, uri.netloc), ("upi", "pay"))
        self.assertEqual(parse_qs(uri.query), {
            "pa": [data["id"]], "pn": ["Sample & Test"], "cu": ["INR"]
        })
        self.assertIn("Sample%20%26%20Test", data["uri"])
        qr = segno.make_qr(data["uri"], error="M").png_data_uri(scale=6, border=4)
        self.assertEqual(data["qr"], qr)

    def test_unconfigured_build_removes_old_destination(self):
        self.output.write_text("old", encoding="utf-8")
        generate(self.output, "", "")
        self.assertFalse(self.output.exists())

    def test_check_rejects_changed_links_images_and_copy_target(self):
        site = self.output.parent
        details = {"id": "test@invalid", "uri": "upi://pay?pa=test@invalid&pn=Test", "qr": "test-qr"}
        link = '<a class="chai-link" href="upi://pay?pa=test@invalid&amp;pn=Test"></a>'
        dialog = '<img id="chai-qr" src="test-qr"><code id="chai-id">test@invalid</code>'
        home = site / "index.html"
        about = site / "about.html"
        home.write_text(link * 2 + dialog, encoding="utf-8")
        about.write_text(link * 3 + dialog, encoding="utf-8")
        check_site(site, details)
        with self.assertRaises(ValueError):
            check_site(site, None)
        for old in ("test-qr", "test@invalid&amp;", ">test@invalid", "upi://pay"):
            html = (link * 3 + dialog).replace(old, "changed", 1)
            about.write_text(html, encoding="utf-8")
            with self.subTest(old=old), self.assertRaises(ValueError):
                check_site(site, details)

    def test_rejects_incomplete_or_malformed_payment_details(self):
        for address, name in [("", "Test"), ("test@invalid", ""),
                              ("test@invalid&am=100", "Test"), ("test@invalid", "A\nB")]:
            with self.subTest(address=address, name=name), self.assertRaises(ValueError):
                generate(self.output, address, name)
            self.assertFalse(self.output.exists())
