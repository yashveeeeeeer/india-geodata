"""Generate optional, publicly visible UPI details for Jekyll during deployment."""
import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, urlencode

import segno


def generate(output, upi_id, name):
    # A rebuild with support disabled must not retain an old payment destination.
    output.unlink(missing_ok=True)
    if not upi_id and not name:
        return
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}@[A-Za-z0-9.-]+", upi_id):
        raise ValueError("Check CHAI_UPI_ID in the Pages build settings")
    if not name.strip() or not name.isprintable() or len(name) > 100:
        raise ValueError("Check CHAI_PAYEE_NAME in the Pages build settings")

    # Leave the amount to the sender. Both payment methods use exactly this URI.
    uri = "upi://pay?" + urlencode({"pa": upi_id, "pn": name, "cu": "INR"},
                                   quote_via=quote, safe="@")
    qr = segno.make_qr(uri, error="M").png_data_uri(scale=6, border=4)
    output.write_text(json.dumps({"id": upi_id, "uri": uri, "qr": qr}),
                      encoding="utf-8")


class PaymentLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        href = fields.get("href") or ""
        if (fields.get("id") == "chai-app" or "chai-link" in (fields.get("class") or "").split()
                or href.lower().startswith(("upi:", "gpay:"))):
            self.links.append(href)
        if fields.get("id") == "chai-qr":
            self.images.append(fields.get("src"))


def check_site(site, details):
    """Catch incorrect links or a stale QR before uploading the Pages artifact."""
    about = site / "about.html"
    required = {site / "index.html", about}
    if not all(page.is_file() for page in required):
        raise ValueError("Missing homepage or About page")
    for page in site.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        parsed = PaymentLinks()
        parsed.feed(html)
        if not details or (page not in required and 'class="site-footer"' not in html):
            if parsed.links or parsed.images:
                raise ValueError(f"Unexpected UPI links in {page}")
            continue
        count = 3 if page == about else 2  # Footer and retry, plus the About link
        if (parsed.links != [details["uri"]] * count or parsed.images != [details["qr"]]
                or f'<code id="chai-id">{details["id"]}</code>' not in html):
            raise ValueError(f"Unexpected UPI payment details in {page}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="Verify a rendered site instead of generating data")
    args = parser.parse_args()
    output = Path(__file__).resolve().parents[1] / "docs/_data/chai.json"
    if args.check:
        check_site(args.check, json.loads(output.read_text(encoding="utf-8")) if output.exists() else None)
    else:
        generate(output, os.getenv("CHAI_UPI_ID", "").strip(), os.getenv("CHAI_PAYEE_NAME", "").strip())
