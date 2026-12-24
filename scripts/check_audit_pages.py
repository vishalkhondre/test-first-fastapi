"""Audit a built release. Run with Playwright, Chromium and PyYAML installed."""
import argparse
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import yaml
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def audit(site):
    chapter_ids = [row["id"] for row in yaml.safe_load(
        (ROOT / "content/course.yml").read_text())["chapters"]]
    pages = ["index", *chapter_ids]
    assert {p.stem for p in site.glob("*.html")} == set(pages), "Expected the full release"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
                context = browser.new_context(color_scheme="light", reduced_motion="reduce")
                context.route("https://**/*", lambda route: route.abort())
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                def check_response(response):
                    if response.url.startswith(base + "/") and response.status >= 400:
                        errors.append(f"{response.status} {response.url}")
                page.on("response", check_response)
                page.goto(f"{base}/index.html")
                appearance = page.get_by_role("combobox", name="Appearance")
                expect(appearance).to_have_value("system")
                page.emulate_media(color_scheme="dark")
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                page.emulate_media(color_scheme="light")
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                appearance.select_option("dark")
                for width in (320, 390, 1280):
                    page.set_viewport_size({"width": width, "height": 850})
                    for slug in pages:
                        page.goto(f"{base}/{slug}.html")
                        try:
                            expect(appearance).to_have_value("dark")
                            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                            expect(page.get_by_role("heading", level=1)).to_have_count(1)
                            expect(page.get_by_role("main")).to_have_count(1)
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                            page.keyboard.press("Tab")
                            expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
                            page.keyboard.press("Enter")
                            assert page.url.endswith("#content")
                            for figure in page.locator("figure:has(svg)").all():
                                expect(figure.locator("figcaption")).to_have_count(1)
                                if slug == "index":
                                    assert page.locator(".route a[data-chapter]").count() == len(chapter_ids)
                                else:
                                    assert figure.locator(".fig-alt p").text_content().strip()
                            for link in page.get_by_role("link", name="", exact=True).all():
                                raise AssertionError(f"Unnamed link {link.get_attribute('href')}")
                            assert not errors, errors
                        except Exception as error:
                            raise AssertionError(f"{slug} at {width}px: {error}") from error
                    print(f"Passed {len(pages)} pages at {width}px")
                page.goto(f"{base}/{chapter_ids[0]}.html")
                complete = page.locator("#mark-complete")
                complete.focus()
                page.keyboard.press("Space")
                expect(complete).to_have_attribute("aria-pressed", "true")
                page.reload()
                expect(complete).to_have_attribute("aria-pressed", "true")
                page.goto(f"{base}/index.html")
                expect(page.locator("#done-count")).to_have_text("1")
                assert page.locator(f'.route a[data-chapter="{chapter_ids[0]}"]').get_attribute("aria-label").endswith("completed")
                appearance.select_option("light")
                page.reload()
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "_site")
    audit(parser.parse_args().site.resolve())
