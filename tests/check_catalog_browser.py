"""Exercise a built site in Chromium without contacting the public site."""

import json
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright

BASE = "https://yashveeeeeeer.github.io/india-geodata/"


def check(site, browser, width, captures):
    errors = []
    context = browser.new_context(viewport={"width": width, "height": 850}, reduced_motion="reduce",
                                  service_workers="block")
    page = context.new_page()
    page.set_default_timeout(6000)
    page.on("pageerror", lambda error: errors.append(str(error)))

    def serve(route):
        url = route.request.url.split("?")[0]
        if not url.startswith(BASE):
            return route.abort()
        path = unquote(url.removeprefix(BASE))
        target = site / (path + "index.html" if url.endswith("/") else path)
        if not target.is_file() or not target.resolve().is_relative_to(site):
            errors.append(url)
            return route.abort()
        route.fulfill(path=target)

    def inspect(name):
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, width)
        if captures:
            page.screenshot(path=captures / f"{name}-{width}.png")

    context.route("**/*", serve)
    page.goto(BASE)
    inspect("home")
    search = page.locator("#catalogSearch")
    for query, target in [("mandal", "admin-subdistricts"), ("pin code", "postal-pincodes"),
                          ("district shapefile", "admin-districts")]:
        search.fill(query)
        page.locator("#" + target).wait_for(state="visible")
    search.fill("doesnotmatchanydataset")
    page.get_by_text("No matching datasets.", exact=False).wait_for()
    assert page.locator(".dataset-card:visible").count() == 0
    search.press("Escape")
    assert page.locator(".category-group[open]").count() == 0
    page.select_option("#categorySelect", "administrative")
    page.locator("#administrative[open]").wait_for()
    search.fill("pin code")
    page.locator("#postal-pincodes").wait_for(state="visible")
    search.press("Escape")
    assert page.locator(".category-group[open]").evaluate_all("els => els.map(e => e.id)") == ["administrative"]
    page.evaluate("""() => {
      catalogSearch.value = 'no-such-dataset';
      catalogSearch.dispatchEvent(new Event('input'));
      categorySelect.value = 'electoral';
      categorySelect.dispatchEvent(new Event('change'));
    }""")
    page.wait_for_function("document.activeElement === document.querySelector('#electoral summary')")
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => setTimeout(done, 0)))")
    assert search.input_value() == "" and not page.locator("#searchStatus").is_visible()
    page.select_option("#categorySelect", "administrative")
    page.locator("#admin-districts .expand-card-btn").first.click()
    inspect("card")
    page.goto(BASE + "#external")
    page.wait_for_selector("#census[open]")
    page.goto(BASE + "#admin-districts")
    page.wait_for_selector("#admin-districts.expanded")
    assert page.locator("#admin-districts .btn-file-dl").first.is_visible()
    actual = page.evaluate("""() => {
      return Object.fromEntries(Array.from(document.querySelectorAll('.dataset-card'), card => {
        if (!card.classList.contains('expanded')) card.querySelector('.expand-card-btn').click();
        return [card.id, Array.from(card.querySelectorAll('.btn-file-dl'), a => a.href)];
      }));
    }""")
    expected = page.evaluate("Object.fromEntries(Object.entries(window.indiaGeodataFiles).map(([key,rows])=>[key,rows.map(r=>new URL(r[3]).href)]))")
    assert actual == expected, [key for key in actual if actual[key] != expected[key]]
    if captures:
        (captures / "expanded.json").write_text(json.dumps(actual), encoding="utf-8")
    for name in ("rural-roads", "pmgsy-roads", "districts"):
        page.goto(BASE + "downloads/" + name + "/" + ("#edition=Census+2011" if name == "districts" else ""))
        page.wait_for_selector("#groupedPicker")
        assert page.get_attribute("#groupedDownload", "href")
        if name != "districts":
            page.select_option("#groupedLayer", index=1)
            assert "layer=" in page.url
            inspect(name)
    assert "2011" in page.get_attribute("#groupedDownload", "href")
    page.select_option("#groupedEdition", "Census 2001")
    assert "2001" in page.get_attribute("#groupedDownload", "href")
    page.locator("#district-preview summary").click()
    page.wait_for_selector(".district-controls select")
    assert page.locator(".district-controls option").count() == 640
    assert "Cuddalore" in page.inner_text("#district-preview output")
    page.locator("#district-preview").evaluate("e => e.scrollIntoView()")
    inspect("preview")
    page.select_option(".district-controls select", index=2)
    assert "Cuddalore" not in page.inner_text("#district-preview output")
    page.goto(BASE + "datasets/admin-villages/")
    inspect("villages")
    page.route("**/catalog-files.js*", lambda route: route.abort())
    page.goto(BASE + "#admin-districts")
    page.wait_for_selector("#admin-districts a[href$='#dataset-files']")
    assert not errors, errors
    context.close()

    no_js = browser.new_context(java_script_enabled=False, service_workers="block")
    no_js.route("**/*", serve)
    tab = no_js.new_page()
    tab.goto(BASE)
    assert tab.locator(".dataset-title a").count() == len(actual)
    for path in ("datasets/admin-villages/", "downloads/districts/"):
        tab.goto(BASE + path)
        assert tab.locator("#dataset-details .btn-file-dl").first.is_visible()
    assert not errors, errors
    no_js.close()
    print(f"Chromium at {width}px checked {len(actual)} cards, picker state, preview and fallbacks")


if __name__ == "__main__":
    with sync_playwright() as api:
        chromium = api.chromium.launch()
        for size in (1280, 360):
            check(Path(sys.argv[1]).resolve(), chromium, size, Path(sys.argv[2]) if len(sys.argv) > 2 else None)
        chromium.close()
