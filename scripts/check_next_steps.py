"""Replay the chapter's Python examples and check the final course navigation."""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "content/chapters/next-steps.md").read_text()
FOCUSED = "tests/test_flags_api.py::test_filter_flags_by_saved_switch"


def replay(project):
    test, solution = re.findall(r"^```python\n([\s\S]*?)^```$", TEXT, re.M)
    tests = project / "tests/test_flags_api.py"
    with tests.open("a") as f:
        f.write("\n\n" + test)

    def run(args, status, expected):
        result = subprocess.run(["docker", "compose", "exec", "-T", "web", *args], cwd=project,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout, flush=True)
        assert result.returncode == status and expected in result.stdout, expected

    run(["pytest", "-q", FOCUSED], 1, "3 failed, 1 passed")
    router = project / "app/api/flags.py"
    old = router.read_text()
    start = old.index('@router.get("", response_model=list[FlagRead])')
    stop = old.index("async def require_flag", start)
    router.write_text(old[:start] + solution + "\n\n" + old[stop:])
    run(["pytest", "-q", FOCUSED], 0, "4 passed")
    run(["sh", "check.sh"], 0, "71 passed")


def browser_check(site):
    from playwright.sync_api import sync_playwright

    home = (site.resolve() / "index.html").as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
        page = browser.new_page()
        page.route("https://**/*", lambda route: route.abort())
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 860})
            page.goto(home)
            assert page.locator(".route a").count() == 20
            page.locator('.route a[href="next-steps.html"]').click()
            assert page.locator("h1").inner_text() == "Next steps"
            box = page.locator("article details")
            assert not box.evaluate("el => el.open")
            box.locator("summary").press("Enter")
            assert box.evaluate("el => el.open")
            assert "if enabled is not None" in box.locator("pre").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth") == width
            page.locator("#mark-complete").press("Space")
            page.reload()
            assert page.locator("#mark-complete").get_attribute("aria-pressed") == "true"
            page.locator(".prevnext .next").click()
            assert page.url == home + "#map"
            assert page.locator("#done-count").inner_text() == "1"
            page.locator('.route a[href="next-steps.html"]').click()
            page.locator("#mark-complete").press("Space")
            print(f"{width}px: 20 chapters, worked solution, progress and map link passed")
        browser.close()


if __name__ == "__main__":
    mode, path = sys.argv[1:]
    {"replay": replay, "page": browser_check}[mode](Path(path))
