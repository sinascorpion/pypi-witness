from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for width in [390, 1280]:
        page = browser.new_page(viewport=dict(width=width,height=900))
        page.goto(sys.argv[1] if len(sys.argv)>1 else Path('site/index.html').resolve().as_uri())
        for control, expected in [('button[type=submit]', 'MATCH'), ('#negative','MISMATCH')]:
            page.click(control)
            page.wait_for_function("() => !['Ready','Checking…'].includes(document.querySelector('#status').textContent)")
            actual = page.inner_text('#status')
            print(width, actual)
            assert actual == expected
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.fill('#pkg','../foo')
        page.click('button[type=submit]')
        assert page.is_disabled('#download')
        assert page.inner_text('#status') == 'Invalid claim'
    browser.close()
