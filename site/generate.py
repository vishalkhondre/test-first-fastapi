#!/usr/bin/env python3
"""Build the course site from content/ into _site/ (or the --out directory).

Follows the AI SDLC design system v1.1 through the shared stylesheet (site/assets/style.css, taken
from vishalkhondre/ai-sdlc-kpis-map) plus site/assets/course.css for course components.

Rules enforced here:
  * Code shown on a page is read from a project checkpoint ({{file}}, {{diff}}, {{tree}}).
  * Command output shown on a page is a capture written by a replay or capture script ({{output}}).
  * A chapter whose status is not `ready` is never linked.
  * --reading publishes a reviewed prefix. --release requires all chapters to be reviewed.

Usage: python site/generate.py --project /path/to/test-first-fastapi-project [--preview|--release]
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

import markdown
from markdown.extensions.toc import slugify
import yaml

ROOT = Path(__file__).resolve().parent.parent
BANDS = {  # stroke, fill, dark text (design system v1.1)
    "context": ("#D29A3A", "#FDF6E9", "#7A4E0E"),
    "lifecycle": ("#A1A1AA", "#F7F7F8", "#27272A"),
    "core": ("#4C66E6", "#EEF1FD", "#2B3A99"),
}
ICONS = {
    "map": "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2z M9 4v14 M15 6v14",
    "check": "M5 12.5l4.5 4.5L19 7.5",
    "arrow": "M5 12h14 M13 6l6 6-6 6",
    "back": "M19 12H5 M11 6l-6 6 6 6",
    "clock": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7v5l3 2",
    "tag": "M3 12V4h8l10 10-8 8L3 12z M7.5 8.5h.01",
    "eye": "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
    "alert": "M12 3 2 20h20L12 3z M12 10v5 M12 17.5v.5",
    "flag": "M5 21V4 M5 4h12l-2 4 2 4H5",
    "book": "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2V5z M8 7h7",
    "play": "M7 4l12 8-12 8V4z",
}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
         '&family=JetBrains+Mono:wght@400;500;600&display=swap">')
BLOCKS = {  # fenced block name -> (title, icon)
    "predict": ("Predict", "eye"), "failed": ("If it failed", "alert"), "checkpoint": ("Checkpoint", "tag"),
    "check": ("Check yourself", "book"), "try": ("Try it", "play"), "note": ("Note", "flag"),
}
PROJECT: Path


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def icon(name: str, size: int = 18) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
            f'focusable="false"><path d="{ICONS[name]}"/></svg>')


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(PROJECT), *args], check=True, capture_output=True, text=True).stdout


# --------------------------------------------------------------------------- figures

def mono(x, y, text, size=12, weight=400, fill="#1E2233", anchor="start") -> str:
    return (f'<text x="{x}" y="{y}" font-family="JetBrains Mono, monospace" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(text)}</text>')


def node(x, y, w, h, label, tag="", new=False, dashed=False) -> str:
    stroke, fill, width = ("#4C66E6", "#EEF1FD", 1.5) if new else ("#CBCED6", "#FFFFFF", 1)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" '
           f'stroke-width="{width}"{dash}/>' + mono(x + 14, y + 23, label, 12.5, 500))
    if tag:
        out += mono(x + 14, y + 41, tag, 10, 400, "#6B728A")
    if new:
        out += (f'<rect x="{x + w - 46}" y="{y - 8}" width="36" height="16" rx="8" fill="#4C66E6"/>'
                + mono(x + w - 28, y + 3.5, "NEW", 9.5, 600, "#FFFFFF", "middle"))
    return out


def arrow(x1, y1, x2, y2, label="", dashed=False, lx=None, ly=None) -> str:
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    colour = "#059669" if dashed else "#8F94A3"
    out = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="1"{dash} '
           f'marker-end="url(#ah{"g" if dashed else ""})"/>')
    if label:
        out += mono(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 6,
                    label, 10, 400, "#6B728A", "middle")
    return out


def svg_wrap(w, h, body, label) -> str:
    defs = ('<defs><pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">'
            '<circle cx="1" cy="1" r="1" fill="#E4E6EB"/></pattern>'
            '<marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0l8 4-8 4z" fill="#8F94A3"/></marker>'
            '<marker id="ahg" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0l8 4-8 4z" fill="#059669"/></marker></defs>')
    return (f'<svg class="sysfig" style="max-width:{w}px;margin:0 auto" viewBox="0 0 {w} {h}" width="{w}" role="img" aria-label="{esc(label)}" '
            f'xmlns="http://www.w3.org/2000/svg">{defs}<rect width="{w}" height="{h}" fill="#FFFFFF"/>'
            f'<rect width="{w}" height="{h}" fill="url(#dots)"/>{body}</svg>')


def fig_system(course: dict, chapter_id: str) -> tuple[str, str]:
    """The growing system figure: what exists at the end of this chapter, new parts in accent."""
    order = [c["id"] for c in course["chapters"]]
    upto = order.index(chapter_id)
    seen = {n["id"]: n for n in course["system"] if order.index(n["since"]) <= upto}
    NW, NH, X0, Y0, DX, DY = 176, 54, 30, 46, 250, 88
    pos = lambda n: (X0 + n["col"] * DX, Y0 + n["row"] * DY)
    body = ""
    if "compose" in seen:
        new = seen["compose"]["since"] == chapter_id
        x, y = X0 + DX - 16, Y0 - 30
        body += (f'<rect x="{x}" y="{y}" width="{DX + NW + 32}" height="{DY + NH + 46}" rx="6" fill="none" '
                 f'stroke="{"#4C66E6" if new else "#A1A1AA"}" stroke-width="{1.5 if new else 1}" stroke-dasharray="6 4"/>'
                 + mono(x + 12, y + 16, "DOCKER COMPOSE", 10, 600, "#4C66E6" if new else "#6B728A"))
    relationships = []
    for e in course["edges"]:
        if e["from"] not in seen or e["to"] not in seen or order.index(e["since"]) > upto:
            continue
        relationships.append(f'{seen[e["from"]]["label"]} {e["label"]} {seen[e["to"]]["label"]}.')
        (ax, ay), (bx, by) = pos(seen[e["from"]]), pos(seen[e["to"]])
        if ay == by:
            body += arrow(ax + NW, ay + NH / 2, bx, by + NH / 2, e["label"])
        elif ax == bx:
            body += arrow(ax + NW / 2, ay + NH, bx + NW / 2, by, e["label"], lx=ax + NW / 2 + 52, ly=(ay + NH + by) / 2 + 4)
        else:
            body += arrow(ax, ay + NH - 8, bx + NW, by + 10, e["label"], lx=bx + NW + 30, ly=by + 2)
    names, added = [], []
    for n in seen.values():
        if n["id"] == "compose":
            (added if n["since"] == chapter_id else names).append("Docker Compose")
            continue
        x, y = pos(n)
        new = n["since"] == chapter_id
        body += node(x, y, NW, NH, n["label"], n.get("tag", ""), new=new)
        (added if new else names).append(n["label"])
    rows = max(n["row"] for n in seen.values() if n["id"] != "compose") + 1
    cols = max(n["col"] for n in seen.values()) + 1
    w, h = X0 * 2 + (cols - 1) * DX + NW + (16 if "compose" in seen else 0), Y0 + (rows - 1) * DY + NH + 34
    alt = "This chapter adds: " + ", ".join(added) + "." if added else "Nothing new is added."
    if names:
        alt += " Already built: " + ", ".join(names) + "."
    alt = " ".join([alt, *relationships])
    if "compose" in seen:
        alt += " The dashed outline marks the Compose services."
    return svg_wrap(max(w, 500), h, body, "The system at the end of this chapter"), alt


def fig_rollout() -> tuple[str, str]:
    body = mono(18, 26, "CHECKOUT-DEMO · FIRST 12 OF 100 BUCKETS", 12, 600)
    for y, limit in [(50, 10), (132, 11)]:
        body += mono(18, y + 24, f"{limit}%", 15, 600)
        for i in range(12):
            x = 86 + i * 53
            fill = "#D9F3E9" if i < limit else "#E8EAF2"
            body += (f'<rect x="{x}" y="{y}" width="48" height="56" rx="5" fill="{fill}"/>'
                     + mono(x+24, y+21, str(i), 13, 600, anchor="middle")
                     + mono(x+24, y+42, "IN" if i < limit else "OUT", 11, 600, anchor="middle"))
    body += mono(18, 219, "u3 stays in bucket 9. Only bucket 10, including u24, joins at 11%.", 12, 500)
    return svg_wrap(736, 240, body, "What changes when rollout increases from 10% to 11%?"), (
        "At 10 percent, buckets 0 through 9 are in. At 11 percent bucket 10 joins. "
        "User u3 stays in bucket 9 and u24 stays in bucket 10. Buckets 11 through 99 remain out.")


def fig_cache() -> tuple[str, str]:
    body = (node(12, 94, 146, 60, "base", "Python 3.13")
            + arrow(158, 110, 260, 52, "from")
            + arrow(158, 138, 260, 196, "from")
            + node(260, 22, 204, 60, "dependencies", "uv installs /opt/venv")
            + node(260, 166, 204, 60, "runtime", "Python + venv + app")
            + arrow(362, 82, 362, 166, "")
            + mono(380, 128, "copy /opt/venv only", 12, 500)
            + arrow(464, 196, 566, 196, "ship")
            + node(566, 166, 156, 60, "Release image", "No uv on PATH"))
    return svg_wrap(736, 246, body, "Which files reach the release image?"), (
        "Both dependencies and runtime start from base. Only the virtual environment "
        "crosses from dependencies into runtime. The runtime also copies the app and migrations.")


def fig_history() -> tuple[str, str]:
    body = (node(12, 38, 184, 60, "Decide", "request session")
            + arrow(196, 68, 268, 68, "then")
            + node(268, 38, 198, 60, "Send final body", "HTTP response")
            + arrow(466, 68, 538, 68, "then")
            + node(538, 38, 186, 60, "Write log", "new session")
            + mono(12, 134, "A failed write here cannot change the response already sent.", 13, 500))
    return svg_wrap(736, 158, body, "When does the write start?"), (
        "The route decides using the request session. The app sends the final response body "
        "before the background task opens its own session to write the log.")


def fig_doubles() -> tuple[str, str]:
    body = mono(22, 28, "GET /flags/new-checkout/evaluation", 13, 600)
    for i, (label, result, reason) in enumerate([
        ("Enabled row", "200 · On", "flag_enabled"),
        ("No row", "200 · Off", "flag_not_found"),
        ("Lookup timeout", "503", "No decision"),
    ]):
        y = 48 + 76 * i
        body += (node(22, y, 186, 56, label, "lookup")
                 + arrow(208, y + 28, 303, y + 28, "API")
                 + node(303, y, 152, 56, result, "response")
                 + arrow(455, y + 28, 534, y + 28, "means")
                 + node(534, y, 180, 56, reason, "meaning"))
    return svg_wrap(736, 278, body, "What did the lookup tell us?"), (
        "With no targeting and a full rollout, an enabled row gives 200 and flag_enabled. "
        "No row gives 200 and flag_not_found. A SQLAlchemy timeout gives 503 without a decision.")


def fig_target() -> tuple[str, str]:
    body = mono(22, 28, "SAVED FLAG · new-checkout is on for staff", 13, 600)
    for i, (label, result, reason) in enumerate([
        ("group=staff", "On", "group_match"),
        ("group=guest", "Off", "group_mismatch"),
        ("No group supplied", "Off", "group_missing"),
    ]):
        y = 48 + 76 * i
        body += (node(22, y, 186, 56, label, "request")
                 + arrow(208, y + 28, 303, y + 28, "ask")
                 + node(303, y, 152, 56, result, "decision")
                 + arrow(455, y + 28, 534, y + 28, "why")
                 + node(534, y, 180, 56, reason, "reason"))
    return svg_wrap(736, 278, body, "One saved rule, three requests"), (
        "For an enabled flag targeted to staff, staff gets on with group_match. "
        "A guest gets off with group_mismatch. Omitting the group gives off with group_missing.")


def fig_switch() -> tuple[str, str]:
    body = (mono(22, 28, "ONE KEY · THREE STATES", 12, 600)
            + node(22, 48, 174, 60, "On", "flag_enabled")
            + arrow(196, 78, 281, 78, "PATCH")
            + node(281, 48, 174, 60, "Off", "flag_disabled")
            + arrow(455, 78, 540, 78, "DELETE")
            + node(540, 48, 174, 60, "Missing", "flag_not_found")
            + mono(22, 140, "GET returns 200", 12, 500)
            + mono(281, 140, "GET returns 200", 12, 500)
            + mono(540, 140, "GET returns 404", 12, 500))
    return svg_wrap(736, 162, body, "What happens to a saved flag?"), (
        "Switching an enabled flag off leaves the record readable and changes the reason to flag_disabled. "
        "Deleting it makes the record lookup return 404 and the evaluation reason becomes flag_not_found.")


def fig_deploy() -> tuple[str, str]:
    body = (mono(22, 28, "ONE PUSH · THREE RUNNERS", 12, 600)
            + node(22, 48, 175, 62, "check", "17 tests · dev image")
            + arrow(197, 79, 278, 79, "pass")
            + node(278, 48, 175, 62, "package", "build release image")
            + arrow(453, 79, 557, 79, "archive")
            + node(557, 48, 175, 62, "deploy", "load · migrate · run")
            + mono(22, 148, "The last runner checks /health and /flags over HTTP, then stops the services.", 12, 500))
    return svg_wrap(754, 170, body, "How the release image reaches a new machine"), (
        "The check job tests the development setup. If it passes, package builds a release image. "
        "Deploy loads that saved image on a fresh runner, migrates Postgres, starts the API, "
        "requests health and flags over HTTP, then stops the services.")


def fig_ci() -> tuple[str, str]:
    body = (mono(22, 28, "THREE PUSHES TO ONE BRANCH", 12, 600)
            + node(22, 48, 186, 60, "1. Add workflow", "Pass · 17 tests")
            + arrow(208, 78, 276, 78, "edit")
            + node(276, 48, 186, 60, "2. Expect 201", "Fail · 1 test")
            + arrow(462, 78, 530, 78, "fix")
            + node(530, 48, 186, 60, "3. Restore 200", "Pass · 17 tests")
            + mono(22, 140, "Each push starts a new run. The failed run stays in the history.", 12, 500))
    return svg_wrap(738, 162, body, "Three commits and three separate results"), (
        "The first push adds the workflow and passes 17 tests. Changing the expected status to 201 "
        "breaks one test. Restoring 200 gives a new passing run. The earlier failure remains visible.")


def fig_checks() -> tuple[str, str]:
    body = (mono(22, 28, "sh check.sh", 13, 600)
            + node(22, 50, 180, 56, "1. Lint", "ruff check")
            + arrow(202, 78, 278, 78, "pass")
            + node(278, 50, 180, 56, "2. Format", "ruff format --check")
            + arrow(458, 78, 534, 78, "pass")
            + node(534, 50, 180, 56, "3. Test", "pytest + coverage")
            + mono(22, 140, "A failure stops the script. Fix it and start again at step 1.", 12, 500))
    return svg_wrap(736, 164, body, "Order of local checks"), (
        "The script checks lint first, then formatting, then runs tests with coverage. "
        "If a command fails, later commands do not run.")


def fig_fixtures() -> tuple[str, str]:
    body = (mono(22, 26, "RUNNING SERVICE", 12, 600)
            + node(22, 44, 164, 54, "Browser", "via Uvicorn")
            + arrow(186, 71, 282, 71, "/health")
            + node(282, 44, 172, 54, "FastAPI", "get_session")
            + arrow(454, 71, 548, 71, "SELECT 1")
            + node(548, 44, 166, 54, "flagpost", "development")
            + mono(22, 136, "DURING A TEST", 12, 600)
            + node(22, 154, 164, 54, "AsyncClient", "in pytest")
            + arrow(186, 181, 282, 181, "/health")
            + node(282, 154, 172, 54, "FastAPI", "use_test_session")
            + arrow(454, 181, 548, 181, "SELECT 1")
            + node(548, 154, 166, 54, "flagpost_test", "disposable"))
    return svg_wrap(736, 232, body, "Which database gets the query?"), (
        "The browser reaches the running health route through Uvicorn. Its session queries flagpost. "
        "The test client calls the same route in pytest. A replacement session queries flagpost_test.")


def fig_database() -> tuple[str, str]:
    body = (mono(22, 24, "HEALTH CHECK", 12, 600)
            + node(22, 44, 170, 54, "Browser", "GET /health")
            + arrow(192, 71, 280, 71, "HTTP")
            + node(280, 44, 170, 54, "FastAPI", "returns ok")
            + mono(22, 136, "SCHEMA CHANGE", 12, 600)
            + node(22, 156, 170, 54, "Alembic", "in web")
            + arrow(192, 183, 280, 183, "SQL")
            + node(280, 156, 170, 54, "Postgres", "in db")
            + arrow(450, 183, 540, 183, "writes")
            + node(540, 156, 170, 54, "db-data", "named volume"))
    return svg_wrap(736, 234, body, "Which operation needs Postgres?"), (
        "FastAPI answers the browser’s health request without contacting Postgres. "
        "Alembic runs in web and sends SQL to Postgres in db. Postgres stores its files in db-data.")


def fig_container() -> tuple[str, str]:
    body = (mono(22, 28, "YOUR COMPUTER", 12, 600)
            + '<rect x="300" y="14" width="418" height="248" rx="8" stroke="#4C66E6" fill="#F7F9FF"/>'
            + mono(315, 38, "WEB CONTAINER · NEW", 12, 600, "#2B3A99")
            + node(22, 60, 172, 54, "Browser", "127.0.0.1:8000")
            + node(316, 60, 165, 54, "Uvicorn", "port 8000")
            + node(548, 60, 154, 54, "FastAPI", "GET /health")
            + arrow(194, 87, 316, 87, "port 8000")
            + arrow(481, 87, 548, 87, "calls")
            + node(22, 148, 172, 54, "Project folder", "your source files")
            + arrow(194, 175, 316, 175, "bind mount")
            + node(316, 148, 165, 54, "/app", "app/ and tests/")
            + node(548, 148, 154, 54, "/opt/venv", "Python packages")
            + mono(315, 235, "The mount covers /app. It leaves /opt/venv alone.", 11))
    return svg_wrap(736, 278, body, "One container, two paths"), (
        "The browser connects to port 8000 on your computer. Docker forwards the request to Uvicorn "
        "on port 8000 in the web container. Uvicorn calls FastAPI. The project folder appears at /app "
        "inside the container. Installed packages remain separate in /opt/venv.")


def fig_tdd_loop() -> tuple[str, str]:
    body = (node(30, 50, 170, 54, "1 · RED", "write a test that fails")
            + node(250, 50, 170, 54, "2 · GREEN", "least code to pass")
            + node(470, 50, 170, 54, "3 · REFACTOR", "tidy, tests still pass")
            + arrow(200, 77, 250, 77) + arrow(420, 77, 470, 77)
            + '<path d="M555 104 V136 H115 V108" fill="none" stroke="#059669" stroke-width="1" '
              'stroke-dasharray="5 4" marker-end="url(#ahg)"/>'
            + mono(335, 152, "next behaviour", 10, 400, "#065F46", "middle"))
    return svg_wrap(670, 170, body, "The red, green, refactor loop"), (
        "Three steps in a loop. Red: write a test that fails. Green: write the least code that makes it pass. "
        "Refactor: tidy the code while the tests still pass. Then start again with the next behaviour.")


def fig_end_state() -> tuple[str, str]:
    body = (node(30, 40, 180, 54, "A teammate", "creates a flag")
            + node(30, 150, 180, 54, "Your application", "chooses a checkout")
            + node(300, 95, 190, 54, "Flagpost", "the service you build", new=True)
            + node(580, 95, 150, 54, "Postgres", "stores the flags")
            + arrow(210, 67, 300, 108, "POST /flags", lx=262, ly=74)
            + arrow(210, 177, 300, 138, "GET …/evaluation", lx=268, ly=176)
            + arrow(490, 122, 580, 122, "reads · writes"))
    return svg_wrap(760, 232, body, "Who uses Flagpost"), (
        "A teammate creates a flag by calling POST /flags. Your application asks Flagpost whether a "
        "flag is on by calling GET /flags/{key}/evaluation. Flagpost reads and writes flags in Postgres.")


def fig_test_levels() -> tuple[str, str]:
    body = (mono(30, 30, "UNIT TESTS · no database, no web layer", 10, 600, "#6B728A")
            + node(30, 42, 170, 54, "test_evaluation", "FlagState or None") + node(290, 42, 170, 54, "evaluate()", "pure function")
            + arrow(200, 69, 290, 69, "calls")
            + mono(30, 142, "API TESTS · the whole request", 10, 600, "#6B728A")
            + node(30, 154, 170, 54, "test_flags_api", "in-process client") + node(290, 154, 212, 54, "/flags/{key}/evaluation", "route")
            + node(590, 154, 150, 54, "Postgres", "test database")
            + arrow(200, 181, 290, 181, "HTTP") + arrow(502, 181, 590, 181, "reads")
            + arrow(375, 154, 375, 96, "calls", lx=400, ly=129))
    return svg_wrap(770, 236, body, "Two levels of test for one behaviour"), (
        "Unit tests call the evaluate function directly, with no database and no web layer. API tests send an HTTP "
        "request to the evaluation route, which reads the flag from the test database and asks the same function.")


def fig_course_map(course: dict) -> tuple[str, str]:
    NW, NH, GX, GY, PER = 162, 50, 12, 12, 5
    LABEL_W, X0, body, y = 196, 16, "", 16
    number = {c["id"]: i + 1 for i, c in enumerate(course["chapters"])}
    for part in course["parts"]:
        stroke, fill, dark = BANDS[part["colour"]]
        chapters = [c for c in course["chapters"] if c["part"] == part["id"]]
        rows = -(-len(chapters) // PER)
        bh = rows * (NH + GY) + GY + 8
        bw = LABEL_W + PER * (NW + GX) + GX + 8
        body += (f'<g class="band"><rect x="{X0}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
                 f'<text x="{X0 + 16}" y="{y + 28}" font-size="12.5" font-weight="600" fill="{dark}" letter-spacing=".06em">{esc(part["short"])}</text>'
                 f'<text x="{X0 + 16}" y="{y + 50}" font-size="13" font-weight="500" fill="{dark}">{esc(part["role"][:30])}</text>')
        for i, line in enumerate(part["notes"]):
            body += f'<text x="{X0 + 16}" y="{y + 72 + i * 17}" font-size="12" fill="#6B6B75">{esc(line)}</text>'
        for i, c in enumerate(chapters):
            x = X0 + LABEL_W + GX + (i % PER) * (NW + GX)
            ny = y + GY + 4 + (i // PER) * (NH + GY)
            ready = c["status"] == "ready"
            dash = "" if ready else ' stroke-dasharray="4 3"'
            inner = (f'<rect x="{x}" y="{ny}" width="{NW}" height="{NH}" rx="6" fill="#FFFFFF" stroke="{stroke}" stroke-width="1"{dash}/>'
                     f'<text x="{x + 10}" y="{ny + 19}" font-family="JetBrains Mono, monospace" font-size="10" fill="#6B6B75">{number[c["id"]]:02d}</text>'
                     f'<text x="{x + 10}" y="{ny + 37}" font-size="12.5" font-weight="{600 if ready else 500}" fill="{dark if ready else "#6B6B75"}"'
                     f'{" text-decoration=\"underline\"" if ready else ""}>{esc(c["title"])}</text>'
                     f'<path class="tick" d="M{x + NW - 24} {ny + 15}l4 4 8-9" fill="none" stroke="#059669" stroke-width="2" '
                     f'stroke-linecap="round" stroke-linejoin="round" visibility="hidden"/>')
            if ready:
                body += (f'<a class="chapnode" href="{c["id"]}.html" data-chapter="{c["id"]}" '
                         f'aria-label="Chapter {number[c["id"]]}: {esc(c["title"])}. {esc(c["outcome"])}">{inner}</a>')
            else:
                body += f"<g>{inner}</g>"
        body += "</g>"
        y += bh + 14
    w = X0 * 2 + LABEL_W + PER * (NW + GX) + GX + 8
    svg = (f'<svg class="coursemap" viewBox="0 0 {w} {y + 2}" width="{w}" role="group" '
           f'aria-label="Course map: {len(course["chapters"])} chapters in {len(course["parts"])} parts" '
           f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{body}</svg>')
    return svg, ""


def figure_html(n: int, svg: str, caption: str, alt: str) -> str:
    alt_html = f'<details class="fig-alt"><summary>Text equivalent</summary><p>{esc(alt)}</p></details>' if alt else ""
    return (f'<figure class="sys fade"><div class="diagram-frame">{svg}</div>'
            f'<figcaption><b>Figure {n}.</b> {esc(caption)}</figcaption>{alt_html}</figure>')


# --------------------------------------------------------------------------- directives

def code_block(title: str, source: str, body: str, kind: str = "code") -> str:
    return (f'<div class="codeblock {kind}"><div class="code-head"><span class="code-title">{esc(title)}</span>'
            f'<span class="code-src">{esc(source)}</span></div><pre><code>{body}</code></pre></div>')


def d_file(checkpoint: str, path: str) -> str:
    return code_block(path, f"from checkpoint {checkpoint}", esc(git("show", f"{checkpoint}:{path}")))


def d_diff(old: str, new: str, path: str) -> str:
    raw = git("diff", "-U2", old, new, "--", path).splitlines()
    lines = []
    for line in raw[4:]:  # skip the diff header
        cls = "add" if line.startswith("+") else "del" if line.startswith("-") else "hunk" if line.startswith("@@") else ""
        lines.append(f'<span class="{cls}">{esc(line)}</span>' if cls else esc(line))
    return code_block(path, f"changes from {old} to {new}", "\n".join(lines), "diff")


def d_output(cap_id: str, last: int | None) -> str:
    text = (ROOT / "content/outputs" / f"{cap_id}.txt").read_text().rstrip("\n").splitlines()
    cmd, rest = text[0], text[1:]
    cut = last is not None and len(rest) > last
    if cut:
        rest = ["…"] + rest[-last:]
    body = f'<span class="cmd">{esc(cmd)}</span>\n' + esc("\n".join(rest))
    return code_block("Terminal", "captured output" + (", shortened" if cut else ""), body, "term")


def d_tree(checkpoint: str, previous: str | None) -> str:
    files = git("ls-tree", "-r", "--name-only", checkpoint).split()
    old = set(git("ls-tree", "-r", "--name-only", previous).split()) if previous else set()
    hide = {"LICENSE", "README.md"}
    lines, seen_dirs = [], set()
    for f in sorted(files, key=lambda p: (p.count("/") == 0, p)):
        if f in hide:
            continue
        parts = f.split("/")
        for depth in range(1, len(parts)):
            d = "/".join(parts[:depth])
            if d not in seen_dirs:
                seen_dirs.add(d)
                lines.append("  " * (depth - 1) + parts[depth - 1] + "/")
        mark = '  <span class="add">← new</span>' if previous and f not in old else ""
        lines.append("  " * (len(parts) - 1) + esc(parts[-1]) + mark)
    return code_block("Project files", f"at checkpoint {checkpoint}", "\n".join(lines), "tree")


def file_index(repo: str, checkpoint: str) -> str:
    commit = git("rev-parse", f"refs/tags/{checkpoint}^{{commit}}").strip()
    paths = git("ls-tree", "-r", "--name-only", "-z", commit).split("\0")
    groups = {}
    for path in filter(None, paths):
        folder = path.rpartition("/")[0]
        groups.setdefault(folder, []).append(
            f'<li><a href="{esc(repo)}/blob/{commit}/{quote(path, safe="/")}"><code>{esc(path)}</code></a></li>')
    index = []
    for folder, links in sorted(groups.items()):
        label = folder + "/" if folder else "Project root"
        index.append(f'<details><summary>{esc(label)} ({len(links)})</summary>'
                     + "<ul>" + "".join(links) + "</ul></details>")
    return '<div class="blk blk-check file-index">' + "".join(index) + "</div>"


def command_examples(course: dict, current: dict) -> str:
    groups = []
    for number, chapter in enumerate(course["chapters"], start=1):
        if chapter["id"] == current["id"]:
            break
        slug = chapter["id"]
        raw = (ROOT / "content/chapters" / f"{slug}.md").read_text()
        examples = []
        heading = "Getting started"
        last = None
        for item in re.finditer(r"^## ([^\n]+)$|^```bash\n([\s\S]*?)^```$", raw, re.M):
            if item[1]:
                heading = item[1]
            else:
                if heading != last:
                    anchor = "#" + slugify(heading, "-") if last is not None or heading != "Getting started" else ""
                    examples.append(f'<h3><a href="{slug}.html{anchor}">{esc(heading)}</a></h3>')
                    last = heading
                examples.append("<pre><code>" + esc(item[2]) + "</code></pre>")
        if examples:
            title = esc(chapter["title"])
            groups.append(f'<details><summary>{number}. {title}</summary>'
                          f'<p><a href="{slug}.html">Read {title} with these commands</a></p>'
                          + "".join(examples) + "</details>")
    return '<div class="blk blk-check">' + "".join(groups) + "</div>"


def render_chapter_body(course: dict, chapter: dict, text: str) -> tuple[str, list[tuple[str, str]]]:
    stash: list[str] = []
    fig_no = [0]

    def keep(html_block: str) -> str:
        stash.append(html_block)
        return f"\n\nXXBLOCK{len(stash) - 1}XX\n\n"

    def directive(m: re.Match) -> str:
        parts = [p.strip() for p in m.group(1).split("|")]
        words = parts[0].split()
        name, args = words[0], words[1:]
        if name == "file-index":
            return keep(file_index(course["project_repo_url"], args[0]))
        if name == "command-examples":
            return keep(command_examples(course, chapter))
        if name == "solution":
            tag, path = args[:2]
            snippet = git("show", f"{tag}:{path}")
            source = f"from checkpoint {tag}"
            if len(args) == 3:
                a, b = map(int, args[2].split("-"))
                lines = snippet.splitlines(keepends=True)
                if not 1 <= a <= b <= len(lines):
                    raise ValueError(args[2])
                snippet = "".join(lines[a-1:b])
                source = f"{tag} · lines {args[2]}"
            return keep('<div class="blk blk-solution"><details><summary>' + esc(parts[1])
                        + '</summary>' + code_block(path, source, esc(snippet)) + '</details></div>')
        if name == "excerpt":
            tag, path, bounds = args
            a, b = map(int, bounds.split("-"))
            lines = git("show", f"{tag}:{path}").splitlines(keepends=True)
            if not 1 <= a <= b <= len(lines):
                raise ValueError(bounds)
            return keep(code_block(path, f"{tag} · lines {bounds}", esc("".join(lines[a-1:b]))))
        if name == "file":
            return keep(d_file(args[0], args[1]))
        if name == "diff":
            return keep(d_diff(args[0], args[1], args[2]))
        if name == "output":
            last = next((int(a[5:]) for a in args if a.startswith("last=")), None)
            return keep(d_output(args[0], last))
        if name == "step":
            src = (ROOT / "content/steps" / args[0]).read_text().rstrip("\n")
            return keep(code_block(args[1], "interim step; the next step replaces it", esc(src)))
        if name == "tree":
            return keep(d_tree(args[0], args[1] if len(args) > 1 else None))
        if name == "figure":
            svg, alt = {"system": lambda: fig_system(course, chapter["id"]), "tdd-loop": fig_tdd_loop,
                        "cache": fig_cache, "history": fig_history, "doubles": fig_doubles, "rollout": fig_rollout, "target": fig_target, "switch": fig_switch, "deploy": fig_deploy, "ci": fig_ci, "checks": fig_checks, "fixtures": fig_fixtures, "database": fig_database, "container": fig_container, "end-state": fig_end_state, "test-levels": fig_test_levels}[args[0]]()
            fig_no[0] += 1
            for key in ("dots", "ah", "ahg"):
                unique = f"fig-{fig_no[0]}-{key}"
                svg = svg.replace(f'id="{key}"', f'id="{unique}"').replace(f"url(#{key})", f"url(#{unique})")
            return keep(figure_html(fig_no[0], svg, parts[1], parts[2] if len(parts) > 2 else alt))
        raise SystemExit(f"{chapter['id']}: unknown directive {name}")

    def block(m: re.Match) -> str:
        name, custom, inner = m.group(1), m.group(2).strip(), m.group(3)
        title, ic = BLOCKS[name]
        inner = re.sub(r"\{\{(.+?)\}\}", directive, inner)
        if name == "check":
            qa = re.split(r"^\? ", inner, flags=re.M)[1:]
            inner_html = "".join(
                f"<details><summary>{esc(q.split(chr(10), 1)[0])}</summary>{md(q.split(chr(10), 1)[1])}</details>" for q in qa)
        else:
            inner_html = md(inner)
        return keep(f'<aside class="blk blk-{name}"><h3 class="blk-title">{icon(ic, 16)}{md(custom or title).removeprefix("<p>").removesuffix("</p>")}</h3>{inner_html}</aside>')

    def md(src: str) -> str:
        out = markdown.markdown(src, extensions=["fenced_code", "tables"])
        return re.sub(r"(?:<p>)?XXBLOCK(\d+)XX(?:</p>)?", lambda k: stash[int(k.group(1))], out)

    text = re.sub(r"<!-- course-figure: (.*?) -->", r"{{figure \1}}", text)
    text = re.sub(r"\]\(([a-z0-9-]+)\.md(#[a-z0-9-]+)?\)", r"](\1.html\2)", text)

    def questions(match: re.Match) -> str:
        details = []
        for question in re.split(r"^### ", match[1], flags=re.M)[1:]:
            title, answer = question.split("\n", 1)
            label = md(title).removeprefix("<p>").removesuffix("</p>")
            details.append(f"<details><summary>{label}</summary>{md(answer)}</details>")
        if not details:
            raise ValueError("Missing self-check questions")
        return keep('<div class="blk blk-check">' + "".join(details) + "</div>")

    text = re.sub(r"<!-- course-check -->(.*?)<!-- /course-check -->", questions, text, flags=re.S)
    text = re.sub(r"^:::(\w+)(.*?)\n(.*?)\n^:::\s*$", block, text, flags=re.M | re.S)
    text = re.sub(r"\{\{(.+?)\}\}", directive, text)
    engine = markdown.Markdown(extensions=["fenced_code", "tables", "toc"])
    body = engine.convert(text)
    body = re.sub(r"(?:<p>)?XXBLOCK(\d+)XX(?:</p>)?", lambda k: stash[int(k.group(1))], body)
    toc = [(t["id"], t["name"]) for t in engine.toc_tokens if t["level"] == 2]
    return body, toc


# --------------------------------------------------------------------------- pages

def head(title: str, desc: str, repository: str) -> str:
    return (f'<!DOCTYPE html>\n<html lang="en" data-theme="light" data-course="{esc(repository.rstrip('/').rsplit('/', 1)[-1])}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(title)}</title>\n'
            f'<meta name="description" content="{esc(desc)}">\n<link rel="icon" href="favicon.svg" type="image/svg+xml">\n'
            f'{FONTS}\n<link rel="stylesheet" href="assets/style.css">\n<link rel="stylesheet" href="assets/course.css">\n</head>\n')


def topbar(course: dict, current: str) -> str:
    tabs = [("Map", "index.html#map"), ("Chapters", "index.html#chapters"), ("Code", course["project_repo_url"] + "/tree/ch-faster-pipeline")]
    nav = "".join(f'<a href="{h}"{" aria-current=\"page\"" if t == current else ""}>{t}</a>' for t, h in tabs)
    bars = "".join(f'<rect x="2" y="{2 + i * 3.4:.1f}" width="16" height="2.2" rx="1.1" fill="{c}"/>'
                   for i, c in enumerate(["#D29A3A", "#A1A1AA", "#4C66E6", "#10A374", "#0E8FB0"]))
    mark = f'<svg class="brand-mark" viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">{bars}</svg>'
    return (f'<header class="topbar"><div class="topbar-inner"><a class="brand" aria-label="{esc(course['short_title'])} home" href="index.html">{mark}'
            f'<span>{esc(course["short_title"])}</span></a><nav class="tabs" aria-label="Sections">{nav}</nav></div></header>')


def banner(preview: bool) -> str:
    return '<div class="preview-banner" role="note">Review build. Not published.</div>' if preview else ""


def footer(course: dict) -> str:
    return (f'<footer class="footer"><div class="footer-inner"><p class="footer-small">'
            f'<b>{esc(course["title"])}</b> · edition {esc(course["edition"])} · by <a href="{course["author_url"]}">{esc(course["author"])}</a>. '
            f'A free, independent course. All flags, users and data are invented for teaching.</p>'
            f'<p class="footer-small">Text and figures CC BY 4.0 · code MIT · '
            f'<a href="{course["repo_url"]}/tree/course/reading">course source</a> · <a href="{course["project_repo_url"]}/tree/ch-faster-pipeline">project code</a></p>'
            f'<label>Appearance <select id="appearance"><option value="system">System</option>'
            f'<option value="light">Light</option><option value="dark">Dark</option></select></label>'
            f'</div></footer>')


def sidenav(course: dict, current: str) -> str:
    out = ""
    number = {c["id"]: i + 1 for i, c in enumerate(course["chapters"])}
    for part in course["parts"]:
        out += f'<div class="side-title">{esc(part["title"])}</div><ul class="side-chapters">'
        for c in (c for c in course["chapters"] if c["part"] == part["id"]):
            label = f'<span class="n">{number[c["id"]]:02d}</span>{esc(c["title"])}'
            if c["status"] == "ready":
                cur = ' aria-current="page"' if c["id"] == current else ""
                out += f'<li><a href="{c["id"]}.html" data-chapter="{c["id"]}"{cur}>{label}</a></li>'
            else:
                out += f'<li><span class="planned">{label}</span></li>'
        out += "</ul>"
    return out


def chapter_page(course: dict, chapter: dict, meta: dict, text: str, preview: bool) -> str:
    chapters = course["chapters"]
    n, total = chapters.index(chapter) + 1, len(chapters)
    part = next(p for p in course["parts"] if p["id"] == chapter["part"])
    body, toc = render_chapter_body(course, chapter, text)
    ready = [c for c in chapters if c["status"] == "ready"]
    i = ready.index(chapter)
    num = lambda c: chapters.index(c) + 1
    prev_l = (f'<a class="pn prev" href="{ready[i - 1]["id"]}.html">{icon("back", 16)}<span><small>Chapter {num(ready[i - 1])}</small>'
              f'{esc(ready[i - 1]["title"])}</span></a>') if i else "<span></span>"
    next_l = (f'<a class="pn next" href="{ready[i + 1]["id"]}.html"><span><small>Chapter {num(ready[i + 1])}</small>'
              f'{esc(ready[i + 1]["title"])}</span>{icon("arrow", 16)}</a>') if i + 1 < len(ready) else \
        f'<a class="pn next" href="index.html#map"><span><small>Back to</small>the course map</span>{icon("map", 16)}</a>'
    gap = ""
    if i + 1 < len(ready) and num(ready[i + 1]) != n + 1:
        a, b = n + 1, num(ready[i + 1]) - 1
        missing = f"chapter {a} is" if a == b else f"chapters {a} to {b} are"
        gap = f'<p class="pilot-gap">Pilot note: {missing} not written yet, so the next link skips ahead.</p>'
    if not preview and i == len(ready) - 1 and n < total:
        gap = f'<p class="pilot-gap">You’re up to date. Chapter {n + 1}, {esc(chapters[n]["title"])}, isn’t available yet. It will appear on the course map when it’s ready.</p>'
    checkpoint = meta.get("checkpoint")
    chips = (f'<span>{esc(part["short"].title())}</span><span>Chapter {n} of {total}</span>'
             f'<span>{icon("clock", 14)}{chapter["minutes"]} min</span>'
             + (f'<span>{icon("tag", 14)}<code>{esc(checkpoint)}</code></span>' if checkpoint else ""))
    toc_html = "".join(f'<li><a href="#{i_}">{esc(t)}</a></li>' for i_, t in toc)
    return head(f'{chapter["title"]} · {course["title"]}', chapter["outcome"], course["repo_url"]) + f"""<body class="topic">
<a class="skip" href="#content">Skip to content</a>
<div class="progress" aria-hidden="true"><span></span></div>
{topbar(course, "")}{banner(preview)}
<main id="content" class="topic-main">
<div class="wrap topic-grid has-side">
<nav class="sidenav" aria-label="Chapters"><div class="sidenav-inner">{sidenav(course, chapter["id"])}</div></nav>
<article class="prose" data-chapter="{chapter["id"]}">
<nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">{icon("map", 15)}{esc(course["short_title"])}</a><span>/</span><span>{esc(part["title"])}</span></nav>
<div class="chapter-meta">{chips}</div>
<h1>{esc(chapter["title"])}</h1>
<p class="lede"><b>By the end of this chapter:</b> {esc(meta["outcome"])}</p>
{body}
<div class="complete"><button type="button" class="btn" id="mark-complete" data-chapter="{chapter["id"]}">{icon("check", 16)}<span>Mark chapter as complete</span></button></div>
{gap}<nav class="prevnext" aria-label="Chapter navigation">{prev_l}{next_l}</nav>
</article>
<aside class="onpage" aria-label="On this page"><div class="onpage-inner"><div class="onpage-title">On this page</div><ul>{toc_html}</ul></div></aside>
</div></main>
<a class="backpill" href="index.html#map">{icon("map", 16)}Back to the map</a>
{footer(course)}
<script src="assets/app.js"></script><script src="assets/course.js"></script>
</body></html>"""


def home_page(course: dict, preview: bool) -> str:
    svg, _ = fig_course_map(course)
    chapters = course["chapters"]
    first = next(c for c in chapters if c["status"] == "ready")
    title = esc(course["headline"]).replace(esc(course["headline_accent"]), f'<span class="grad">{esc(course["headline_accent"])}</span>', 1)
    ready = [c for c in chapters if c["status"] == "ready"]
    minutes = sum(c["minutes"] for c in ready)
    route = ""
    for part in course["parts"]:
        stroke, fill, dark = BANDS[part["colour"]]
        items = ""
        for c in (c for c in chapters if c["part"] == part["id"]):
            n = chapters.index(c) + 1
            name = (f'<a href="{c["id"]}.html" data-chapter="{c["id"]}">{esc(c["title"])}</a>' if c["status"] == "ready"
                    else f'<span class="plain">{esc(c["title"])}</span>')
            items += f'<li><span class="n">{n:02d}</span>{name}<span class="what">{esc(c["outcome"])}</span></li>'
        route += (f'<div class="cat-band" style="--c:{stroke};--f:{fill};--d:{dark}"><h3>{esc(part["title"])}</h3>'
                  f'<ol class="route">{items}</ol></div>')
    return head(course["title"], course["tagline"], course["repo_url"]) + f"""<body>
<a class="skip" href="#content">Skip to content</a>
{topbar(course, "")}{banner(preview)}
<main id="content"><div class="wrap">
<section class="hero">
<span class="kicker"><span class="dot"></span>Free course · edition {esc(course["edition"])}</span>
<h1>{title}</h1>
<p class="lede">{esc(course["about"])}</p>
<div class="hero-actions"><a class="btn primary" href="{first["id"]}.html">Start with chapter 1</a><a class="btn" href="#map">See the course map</a></div>
<div class="stats"><div class="stat"><b>{len(ready)} of {len(chapters)}</b><span>chapters available</span></div>
<div class="stat"><b>{str(minutes // 60) + " h " if minutes >= 60 else ""}{minutes % 60} min</b><span>estimated for available chapters</span></div>
<div class="stat"><b id="done-count">0</b><span>chapters you have completed</span></div></div>
</section>
<section class="section" id="map"><div class="section-head"><h2>The course map</h2>
<p>Each box is a chapter, in build order. Underlined titles open chapters. A tick means you marked the chapter complete in this browser.</p></div>
<figure class="fade"><div class="diagram-frame">{svg}</div>
<figcaption><b>Figure 1.</b> The whole build: Part 1 gets a tested service running on your machine, Part 2 ships and extends it.</figcaption></figure>
</section>
<section class="section" id="chapters"><div class="section-head"><h2>All chapters</h2>
<p>Each build chapter ends with a saved version of the project you can compare with your own.</p></div>
{route}</section>
</div></main>
{footer(course)}
<script src="assets/app.js"></script><script src="assets/course.js"></script>
</body></html>"""


def main(argv=None) -> int:
    global PROJECT
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path, help="clone of the project repository")
    ap.add_argument("--out", type=Path, default=ROOT / "_site")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--reading", action="store_true", help="Build the reviewed chapters in order")
    mode.add_argument("--release", action="store_true")
    args = ap.parse_args(argv)
    PROJECT = args.project
    course = yaml.safe_load((ROOT / "content/course.yml").read_text())
    chapters = course["chapters"]
    reviewed = course.get("reading_order", [])
    ids = [c["id"] for c in chapters]
    if args.reading or args.release:
        if not reviewed or reviewed != ids[:len(reviewed)] or len(set(ids)) != len(ids):
            raise SystemExit("Reviewed chapters must start at chapter 1 and have no gaps")
        for c in chapters:
            if c["id"] in reviewed:
                if c["status"] != "ready" or c.get("provisional"):
                    raise SystemExit(f"Unfinished chapter: {c['id']}")
            else:
                c["status"] = "planned"
    if args.release and (reviewed != ids or "pilot" in course["edition"].lower()):
        raise SystemExit("Full release requires a complete reviewed edition")
    out = args.out
    if out.is_symlink() or (out.exists() and not out.is_dir()):
        raise SystemExit(f"Output must be a directory: {out}")
    # Recognise older published directories without requiring a new marker file.
    if out.exists() and any(out.iterdir()):
        allowed = {".nojekyll", "assets", "index.html", "favicon.svg", *(f"{slug}.html" for slug in ids)}
        allowed.update(str(Path("assets") / p.relative_to(ROOT / "site/assets"))
                       for p in (ROOT / "site/assets").rglob("*"))
        home = out / "index.html"
        if (any(p.is_symlink() or str(p.relative_to(out)) not in allowed
                or (p.is_dir() and p.relative_to(out) != Path("assets"))
                for p in out.rglob("*"))
                or not home.is_file() or 'src="assets/course.js"' not in home.read_text()):
            raise SystemExit(f"Refusing to replace unrelated files in {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        stage = Path(scratch) / "new"
        backup = Path(scratch) / "previous"
        shutil.copytree(ROOT / "site/assets", stage / "assets")
        shutil.copyfile(ROOT / "site/favicon.svg", stage / "favicon.svg")
        preview = not (args.release or args.reading)
        (stage / "index.html").write_text(home_page(course, preview))
        built = 0
        for chapter in course["chapters"]:
            if chapter["status"] != "ready":
                continue
            raw = (ROOT / "content/chapters" / f"{chapter['id']}.md").read_text()
            _, front, text = raw.split("---\n", 2)
            meta = yaml.safe_load(front)
            (stage / f"{chapter['id']}.html").write_text(chapter_page(course, chapter, meta, text, preview))
            built += 1
        if args.reading or args.release:
            for page in stage.glob("*.html"):
                for link in re.findall(r'\bhref="([^"]+)"', page.read_text()):
                    if link.startswith(("https://", "http://", "mailto:")):
                        continue
                    path, _, anchor = link.partition("#")
                    dest = stage / path if path else page
                    if not dest.is_file() or (anchor and f'id="{anchor}"' not in dest.read_text()):
                        raise SystemExit(f"Broken link in {page.name}: {link}")
        if (out / ".nojekyll").is_file():
            shutil.copyfile(out / ".nojekyll", stage / ".nojekyll")
        if out.exists():
            out.rename(backup)
        try:
            stage.rename(out)
        except OSError:
            if backup.exists():
                backup.rename(out)
            raise
    print(f"built index.html and {built} chapters into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
