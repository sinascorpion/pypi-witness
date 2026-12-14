"""Run browser checks against the local demo or a supplied deployment URL."""
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright, expect
from test_witness import FILE, SHA, NAME, VERSION


def check(page, url):
    page.goto(url)
    assert page.locator("html").get_attribute("lang") == "en"
    status = page.locator("#status")
    download = page.locator("#download")
    submit = page.locator("button[type=submit]")
    for control, expected in [(submit, "MATCH"), (page.locator("#negative"), "MISMATCH")]:
        control.click()
        expect(status).to_have_text(expected, timeout=20000)
        with page.expect_download() as saved:
            download.click()
        evidence = json.loads(saved.value.path().read_text())
        assert evidence["verdict"] == expected
        assert evidence["observed"] == SHA
        assert evidence["expected"] == (SHA if expected == "MATCH" else "0" * 64)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.fill("#pkg", "../foo")
    expect(download).to_be_disabled()
    submit.click()
    expect(status).to_have_text("Invalid claim")
    page.click("button[type=reset]")
    page.fill("#file", "missing.whl")
    submit.click()
    expect(status).to_have_text("MISSING", timeout=20000)

    # Controlled responses cover withdrawal and outages without changing PyPI.
    page.click("button[type=reset]")
    pattern = "https://pypi.org/pypi/**"
    data = dict(info=dict(name=NAME, version=VERSION),
                urls=[dict(filename=FILE, digests=dict(sha256=SHA), yanked=True)])
    page.route(pattern, lambda route: route.fulfill(json=data))
    submit.click()
    expect(status).to_have_text("YANKED")
    page.unroute(pattern)
    page.route(pattern, lambda route: route.fulfill(status=503, body="Unavailable"))
    submit.click()
    expect(status).to_have_text("Unavailable")
    expect(download).to_be_disabled()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else Path("site/index.html").resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for width in [390, 1280]:
            page = browser.new_page(viewport=dict(width=width, height=900))
            check(page, target)
            print(width, "passed")
            page.close()
        browser.close()
