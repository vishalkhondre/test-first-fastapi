#!/usr/bin/env python3
"""Run the captures listed in content/course.yml against project checkpoints.

For this edition use the chapter replay workflows in .github/workflows/ and scripts/check_*.py.
For deliberate command failures set exit_code on the capture entry. Success defaults to zero.
Usage: python scripts/capture.py --project /path/to/test-first-fastapi-project
Needs: git, uv, and a local Postgres with user/password postgres and databases flagpost, flagpost_test.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def git(project: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True, text=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path)
    args = ap.parse_args()
    course = yaml.safe_load((ROOT / "content/course.yml").read_text())
    if not course["captures"]:
        print("No capture entries configured. Use the chapter replay workflows in .github/workflows/ and scripts/check_*.py.", file=sys.stderr)
        return 1
    failed = 0
    for cap in course["captures"]:
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch) / "flagpost"
            subprocess.run(["git", "clone", "-q", str(args.project), str(work)], check=True)
            subprocess.run(["git", "-C", str(work), "checkout", "--detach", "-q", "refs/tags/" + cap["checkpoint"]], check=True)
            for path, source in (cap.get("overlay") or {}).items():
                target = work / path
                if source is None:
                    target.unlink()
                elif source.startswith("@"):
                    ref, ref_path = source[1:].split(":", 1)
                    target.write_text(git(args.project, "show", f"{ref}:{ref_path}"))
                else:
                    shutil.copyfile(ROOT / "content" / source, target)
            subprocess.run(["uv", "sync", "--locked", "-q"], cwd=work, check=True)
            run = subprocess.run(cap["run"], shell=True, cwd=work, capture_output=True, text=True)
            text = run.stdout + run.stderr
            text = text.replace(str(work), "~/flagpost")
            text = "\n".join(line for line in text.splitlines() if "UV_NATIVE_TLS" not in line)
            text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
            out = ROOT / "content/outputs" / f"{cap['id']}.txt"
            last = text.strip().splitlines()[-1] if text.strip() else "(no output)"
            ok = cap["expect"] in text and run.returncode == cap.get("exit_code", 0)
            if ok:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(f"$ {cap['run']}\n{text}")
            failed += 0 if ok else 1
            print(f"{'ok  ' if ok else 'FAIL'} {cap['id']}: {last.strip('= ')}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
