"""Compare the results printed in the lessons with output from a completed course replay.

Usage: python scripts/check_published_captures.py RUN_ID
Requires gh with read access to the course repository's Actions logs.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = "vishalkhondre/test-first-fastapi"


def gh(*args):
    return subprocess.check_output(["gh", *args, "--repo", REPO], text=True)


def main(run_id):
    rules = json.loads((ROOT / "scripts/capture-results.json").read_text())
    referenced = {key for page in (ROOT / "content/chapters").glob("*.md")
                  for key in re.findall(r"\{\{output ([^ }]+)", page.read_text())}
    # The empty-folder replay compares chapter 3's five captures while it runs.
    early = {"first-endpoint/" + name for name in
             ("red-no-app", "red-no-route", "red-body", "green", "refactor")}
    if referenced != set(rules) | early:
        raise ValueError(f"Capture inventory differs: {referenced ^ (set(rules) | early)}")
    run = json.loads(gh("run", "view", run_id, "--json", "jobs,conclusion,workflowName"))
    if run["workflowName"] != "Replay the complete Flagpost course" or run["conclusion"] != "success":
        raise ValueError("Expected a successful full-course replay")
    logs = {}
    for job in run["jobs"]:
        name = job["name"].split(" / ")[0]
        raw = subprocess.check_output(
            ["gh", "api", "--allow-escape-sequences", f"repos/{REPO}/actions/jobs/{job['databaseId']}/logs"], text=True)
        # The Actions runner echoes shell source in cyan before executing it.
        logs[name] = "\n".join(line for line in raw.splitlines() if "\x1b[36;1m" not in line)
    if "PASS: chapter 3, server, checkpoint, recovery and branch exercise" not in logs["early"]:
        raise ValueError("Chapter 3 replay did not finish")
    for key, (job, *results) in rules.items():
        saved = (ROOT / "content/outputs" / (key + ".txt")).read_text()
        for result in results:
            if result not in saved or result not in logs[job]:
                raise ValueError(f"{key}: saved capture or job {job} lacks {result!r}")
    print(f"Verified the recorded results for {len(referenced)} published terminal excerpts")


if __name__ == "__main__":
    main(sys.argv[1])
