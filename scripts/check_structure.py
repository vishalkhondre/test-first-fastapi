"""Check the final structure page against the finished project's Git tag."""
import os
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import sync_playwright

site, project = map(Path, sys.argv[1:])
tag = "refs/tags/ch-faster-pipeline"


def git(*args):
    return subprocess.check_output(["git", "-C", str(project), *args], text=True)


commit = git("rev-parse", tag + "^{commit}").strip()
files = set(git("ls-tree", "-r", "--name-only", tag).splitlines())
prefix = "https://github.com/vishalkhondre/test-first-fastapi-project/blob/" + commit + "/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
    page = browser.new_page()
    page.route("https://**/*", lambda route: route.abort())
    for width in (320, 390, 1280):
        page.set_viewport_size({"width": width, "height": 860})
        page.goto((site.resolve() / "index.html").as_uri())
        page.locator('.route a[href="final-structure.html"]').click()
        assert page.locator("h1").inner_text() == "Final structure"
        links = page.locator(".file-index details li a")
        assert set(links.all_text_contents()) == files and links.count() == len(files)
        for link in links.all():
            assert link.get_attribute("href") == prefix + link.text_content()
        page.get_by_role("link", name="file index", exact=True).click()
        for group in page.locator("article details").all():
            group.locator("summary").press("Enter")
            assert group.evaluate("el => el.open")
            assert page.evaluate("document.documentElement.scrollWidth") == width
            group.locator("summary").press("Enter")
        page.locator("#mark-complete").press("Space")
        page.reload()
        assert page.locator("#mark-complete").get_attribute("aria-pressed") == "true"
        page.locator("#mark-complete").press("Space")
        print(f"{width}px: verified {links.count()} source links, keyboard controls and progress")
    browser.close()
