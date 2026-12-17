import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import search_updates as search


class SearchTests(unittest.TestCase):
    def test_updates_preserve_dates(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "index.html").write_text('<main>Data</main>')
            about = site / "about.html"
            about.write_text('<main>About</main>')
            sitemap = site / "sitemap.xml"
            sitemap.write_text(f'<urlset xmlns="{search.NS}"><url><loc>{search.BASE}</loc></url>'
                               f'<url><loc>{search.BASE}about.html</loc></url></urlset>')
            self.assertEqual(search.prepare(site, {}, "2026-01-01"), [""])
            history = json.loads((site / search.STATE).read_bytes())
            self.assertEqual(search.prepare(site, history, "2026-02-02"), [])
            self.assertNotIn("2026-02-02", sitemap.read_text())
            about.write_text('<main>Updated</main>')
            self.assertEqual(search.prepare(site, history, "2026-03-03"), ["about.html"])
            self.assertIn("2026-01-01", sitemap.read_text())
            self.assertIn("2026-03-03", sitemap.read_text())
            self.assertEqual(search.prepare(site, None, "2026-03-04"), [])
            self.assertNotIn("lastmod", sitemap.read_text())

    def test_scope(self):
        for path in ("/", "//example.com", "../", "data.json", "a/#a", "b/?a", "a/%2E%2E/"):
            with self.assertRaises(ValueError):
                search.paths_only([path])

    @patch.object(search, "urlopen")
    def test_only_changed_urls(self, opened):
        search.notify([])
        opened.assert_not_called()
        search.notify(["datasets/test/", "datasets/test/"])
        payload = json.loads(opened.call_args.args[0].data)
        self.assertEqual(payload["urlList"], [search.BASE + "datasets/test/"])
        self.assertEqual(payload["keyLocation"], search.BASE + search.KEY + ".txt")

    def test_version_parameters(self):
        self.assertEqual(search.fingerprint('<main><script src="x.js?v=abc1"></script></main>'),
                         search.fingerprint('<main><script src="x.js?v=abc2"></script></main>'))
