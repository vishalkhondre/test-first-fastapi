"""Replay the reference in a fresh checkout, or check the generated reading page."""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "content/chapters/command-reference.md"


def examples(text):
    return re.findall(r"^```bash\n([\s\S]*?)^```$", text, re.M)


def replay(project):
    blocks = examples(SOURCE.read_text())
    assert "git clone" in blocks[0]
    # The runner already checked out the same tag. Use one shell for its variables.
    script = "set -eu\n" + "\n".join(blocks[1:])
    result = subprocess.run(["bash", "-c", script], cwd=project, stdin=subprocess.DEVNULL, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, flush=True)
    result.check_returncode()
    for expected in ('"database":"ok"', "67 passed", "5 passed", "201 Created",
                     "204 No Content", "404 Not Found", '"reason":"group_match"',
                     '"reason":"group_mismatch"', '"reason":"flag_disabled"',
                     '"reason":"flag_not_found"', "No new upgrade operations detected.",
                     "Release image checks passed"):
        assert expected in result.stdout, expected


def check_page(site):
    from playwright.sync_api import sync_playwright

    published = (site / "command-reference.html").resolve()
    expected = []
    import yaml
    course = yaml.safe_load((ROOT / "content/course.yml").read_text())
    for chapter in course["chapters"]:
        if chapter["id"] == "command-reference":
            break
        source = ROOT / "content/chapters" / (chapter["id"] + ".md")
        expected.extend(examples(source.read_text()))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
        page = browser.new_page()
        page.route("https://**/*", lambda route: route.abort())
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 860})
            page.goto(published.as_uri())
            assert page.locator("h1").inner_text() == "Command reference"
            assert page.evaluate("document.documentElement.scrollWidth") == width
            page.get_by_role("link", name="Work with a practice flag", exact=True).first.click()
            assert page.url.endswith("#work-with-a-practice-flag")
            groups = page.locator("article details")
            actual = []
            for group in groups.all():
                group.locator("summary").press("Enter")
                assert group.evaluate("el => el.open")
                actual.extend(group.locator("pre code").all_text_contents())
                assert page.evaluate("document.documentElement.scrollWidth") == width
                group.locator("summary").press("Enter")
            assert sorted(expected) == sorted(actual)
            page.locator("#mark-complete").press("Space")
            page.reload()
            assert page.locator("#mark-complete").get_attribute("aria-pressed") == "true"
            page.locator("#mark-complete").press("Space")
            print(f"{width}px: {len(actual)} examples, links, keyboard and progress passed")
        browser.close()


if __name__ == "__main__":
    mode, path = sys.argv[1:]
    {"replay": replay, "page": check_page}[mode](Path(path))
