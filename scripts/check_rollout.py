"""Check a reading build of chapter 14 against the tagged project and test keyboard navigation."""
import argparse
from pathlib import Path
import os
import subprocess
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("site", type=Path)
parser.add_argument("project", type=Path)
args = parser.parse_args()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = b.new_page()
    p.route("https://**/*", lambda route: route.abort())
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    for slug, title, count in [("percentage-rollout", "Percentage rollout", 7)]:
        if not (args.site / (slug + ".html")).exists():
            raise FileNotFoundError(slug)
            continue
        for width in (320, 390, 1280):
            p.set_viewport_size({"width": width, "height": 860})
            p.goto((args.site.resolve() / "index.html").as_uri())
            p.locator(f'.route a[href="{slug}.html"]').click()
            assert p.locator("h1").inner_text() == title
            assert p.evaluate("document.documentElement.scrollWidth") == width
            assert p.locator("figure").count() == 1
            solutions = p.locator(".blk-solution details")
            assert solutions.count() == 4
            for solution in solutions.all():
                assert not solution.evaluate("el => el.open")
                solution.locator("summary").press("Enter")
                assert solution.evaluate("el => el.open")
            assert p.evaluate("document.documentElement.scrollWidth") == width
            examples = p.locator(".codeblock.code").all()
            assert len(examples) == count
            for block in examples:
                name = block.locator(".code-title").inner_text()
                expected = subprocess.check_output(["git", "-C", str(args.project), "show", "refs/tags/ch-"+slug+":"+name], text=True)
                src = block.locator(".code-src").inner_text()
                if "lines " in src:
                    start, end = map(int, src.split("lines ")[1].split("-"))
                    expected = "".join(expected.splitlines(True)[start-1:end])
                assert block.locator("pre").text_content() == expected, name
            questions = p.locator(".blk-check details")
            assert questions.count() == 3
            for question in questions.all():
                question.locator("summary").press("Enter")
                assert question.evaluate("el => el.open")
            p.locator("#mark-complete").press("Space")
            assert p.locator("#mark-complete").get_attribute("aria-pressed") == "true"
            p.reload()
            assert p.locator("#mark-complete").get_attribute("aria-pressed") == "true"
            p.locator("#mark-complete").press("Space")
            assert not errors, errors
            print("PASS", slug, width, "navigation, overflow, exact checkpoint excerpts, questions, saved progress")
    b.close()

for slug in ("percentage-rollout",):
    if not (args.site / (slug + ".html")).exists():
        continue
    import re
    import html
    source = (args.site / (slug + ".html")).read_text()
    for command in re.findall(r'<code class="language-bash">(.*?)</code>', source, re.S):
        subprocess.run(["bash", "-n"], input=html.unescape(command), text=True, check=True)
    print("PASS shell syntax")
