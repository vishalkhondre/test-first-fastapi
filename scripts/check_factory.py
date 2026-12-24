"""Regression checks for publishing and capturing. Run with the course dependencies."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


generate = load(ROOT / "site/generate.py")
capture = load(ROOT / "scripts/capture.py")


class FactoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "site/assets").mkdir(parents=True)
        (self.root / "site/favicon.svg").touch()
        (self.root / "content/chapters").mkdir(parents=True)
        self.manifest = self.root / "content/course.yml"
        self.manifest.write_text(yaml.safe_dump(dict(
            edition="1", chapters=[dict(id="intro", status="ready")], reading_order=["intro"])))
        (self.root / "content/chapters/intro.md").write_text("---\ncheckpoint: ch-intro\n---\nHello")
        self.out = self.root / "published"
        self.enter_patch(generate, "ROOT", self.root)
        self.enter_patch(capture, "ROOT", self.root)

    def enter_patch(self, obj, name, value):
        context = patch.object(obj, name, value)
        context.start()
        self.addCleanup(context.stop)

    def build(self, chapter):
        with patch.object(generate, "home_page", return_value='<script src="assets/course.js"></script>'), \
             patch.object(generate, "chapter_page", return_value=chapter):
            generate.main(["--release", "--out", str(self.out), "--project", str(self.root)])

    def test_broken_link_preserves_previous_site(self):
        self.build("previous")
        with self.assertRaisesRegex(SystemExit, "Broken link"):
            self.build('<a href="missing.html">broken</a>')
        self.assertEqual((self.out / "intro.html").read_text(), "previous")
        (self.out / ".nojekyll").touch()
        self.build("updated")
        self.assertTrue((self.out / ".nojekyll").is_file())
        self.assertEqual((self.out / "intro.html").read_text(), "updated")

    def test_unrelated_file_survives(self):
        self.build("previous")
        (self.out / "notes.txt").write_text("keep")
        with self.assertRaisesRegex(SystemExit, "Refusing"):
            self.build("updated")
        self.assertEqual((self.out / "notes.txt").read_text(), "keep")

    def test_capture_checks_status_before_replacing_output(self):
        entry = dict(id="sample", checkpoint="ch-intro", run="sample", expect="expected")
        self.manifest.write_text(yaml.safe_dump(dict(captures=[entry])))
        out = self.root / "content/outputs/sample.txt"
        out.parent.mkdir()
        out.write_text("original")
        command = subprocess.CompletedProcess([], 1, "expected", "")
        with patch.object(sys, "argv", ["capture", "--project", str(self.root)]), \
             patch.object(capture.subprocess, "run", return_value=command):
            self.assertEqual(capture.main(), 1)
            self.assertEqual(out.read_text(), "original")
            entry["exit_code"] = 1
            self.manifest.write_text(yaml.safe_dump(dict(captures=[entry])))
            self.assertEqual(capture.main(), 0)
            self.assertIn("expected", out.read_text())

    def test_empty_capture_manifest(self):
        self.manifest.write_text("captures: []")
        with patch.object(sys, "argv", ["capture", "--project", str(self.root)]):
            self.assertEqual(capture.main(), 1)


if __name__ == "__main__":
    unittest.main()
