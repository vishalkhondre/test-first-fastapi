"""Check a built chapter in Chromium. Requires Playwright and Chromium."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / "_site"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    page.route("https://**/*", lambda route: route.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    for width in (320, 390, 1280):
        page.set_viewport_size({"width": width, "height": 850})
        page.goto((root / "what-we-build.html").as_uri())
        assert page.evaluate("document.documentElement.scrollWidth") == width
        assert page.locator("h1").count() == 1
        assert page.locator("figure").count() == 1
        assert page.get_by_role("link", name="Test-First FastAPI home").count() == 1
        assert "creates and switches" not in page.content()
        for link in page.locator("a[href]").all():
            url = urlsplit(link.get_attribute("href"))
            if url.scheme:
                continue
            target = root / (url.path or "what-we-build.html")
            assert target.is_file(), target
            if url.fragment:
                assert f'id="{url.fragment}"' in target.read_text(), url
        questions = page.locator(".blk-check details")
        assert questions.count() == 3
        for item in questions.all():
            assert not item.evaluate("e=>e.open")
            item.locator("summary").focus()
            page.keyboard.press("Enter")
            assert item.evaluate("e=>e.open")
        assert not errors, errors
        print("PASS", width, "px, links, heading, home link, figure and keyboard answers")
    browser.close()
