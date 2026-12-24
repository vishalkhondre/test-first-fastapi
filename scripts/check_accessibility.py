"""Scan every release page in light and dark themes using axe-core and Chromium."""
import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def main(site, axe):
    errors = []
    pages = sorted(site.glob("*.html"))
    if not pages:
        raise ValueError(f"No HTML pages in {site}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
        page = browser.new_page(reduced_motion="reduce")
        page.route("https://**/*", lambda route: route.abort())
        for theme in ("light", "dark"):
            for path in pages:
                page.goto(path.resolve().as_uri())
                page.locator("#appearance").select_option(theme)
                page.add_script_tag(path=str(axe.resolve()))
                violations = page.evaluate("""async () => {
                    const result = await axe.run(document, {runOnly: {
                        type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa']
                    }});
                    return result.violations.map(v => [v.id, v.nodes.map(n => n.target)]);
                }""")
                if violations:
                    errors.append((path.name, theme, violations))
        browser.close()
    if errors:
        raise SystemExit("\n".join(str(error) for error in errors))
    print(f"axe-core found no violations in the selected rules on {len(pages)} pages in both themes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("axe", type=Path)
    options = parser.parse_args()
    main(options.site, options.axe)
