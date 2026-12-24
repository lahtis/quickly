# SPDX-License-Identifier: GPL-3.0-or-later
import json
import py_compile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from quickly.cli import main
from quickly.commands.new import create_project, make_variables
from quickly.errors import QuicklyError


class MakeVariablesTest(unittest.TestCase):
    def test_names(self):
        v = make_variables("my-cool_app")
        self.assertEqual(v["pkg"], "my_cool_app")
        self.assertEqual(v["title"], "My Cool App")
        self.assertEqual(v["class_name"], "MyCoolApp")


class CreateProjectTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_creates_expected_files(self):
        p = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        for rel in [
            "pyproject.toml",
            "README.md",
            "my-app.desktop",
            ".gitignore",
            "my_app/__init__.py",
            "my_app/__main__.py",
            "my_app/app.py",
            "my_app/window.py",
            "my_app/ui/main.ui",
        ]:
            self.assertTrue((p / rel).is_file(), rel)

    def test_no_placeholders_left(self):
        p = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        for f in p.rglob("*"):
            self.assertNotIn("{{", f.name)
            if f.is_file():
                text = f.read_text(encoding="utf-8")
                self.assertNotIn("$name", text, f)
                self.assertNotIn("$pkg", text, f)
                self.assertNotIn("$title", text, f)
                self.assertNotIn("$app_id", text, f)

    def test_generated_files_are_valid(self):
        p = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        for py in p.rglob("*.py"):
            py_compile.compile(str(py), doraise=True, cfile=str(self.tmp / "x.pyc"))
        ET.parse(p / "my_app/ui/main.ui")

    def test_generated_files_do_not_inherit_quickly_license(self):
        project = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        self.assertFalse((project / "LICENSE").exists())
        self.assertNotIn("license", json.loads((project / "quickly.json").read_text()))
        for path in project.rglob("*"):
            if path.is_file():
                content = path.read_text(encoding="utf-8")
                self.assertNotIn("GPL-3.0-or-later", content, path)
                self.assertNotIn("Quickly contributors", content, path)
                self.assertNotIn("_quickly_template_notice", content, path)

    def test_selected_license_replaces_template_notices(self):
        project = create_project(
            "ubuntu-application", "my-app", self.tmp, use_git=False, license_identifier="MIT"
        )
        for path in (project / "my_app").rglob("*"):
            if path.is_file() and path.suffix in {".py", ".ui"}:
                content = path.read_text(encoding="utf-8")
                self.assertIn("SPDX-License-Identifier: MIT", content, path)
                self.assertNotIn("GPL-3.0-or-later", content, path)

    def test_rejects_bad_name(self):
        with self.assertRaises(QuicklyError):
            create_project("ubuntu-application", "My App", self.tmp, use_git=False)

    def test_rejects_unknown_template(self):
        with self.assertRaises(QuicklyError):
            create_project("nope", "my-app", self.tmp, use_git=False)

    def test_rejects_existing_directory(self):
        create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        with self.assertRaises(QuicklyError):
            create_project("ubuntu-application", "my-app", self.tmp, use_git=False)


class CliTest(unittest.TestCase):
    def test_explicit_no_license(self):
        with tempfile.TemporaryDirectory() as directory:
            code = main([
                "new", "ubuntu-application", "demo", "--dir", directory,
                "--no-git", "--license", "none",
            ])
            self.assertEqual(code, 0)
            self.assertFalse((Path(directory) / "demo" / "LICENSE").exists())

    def test_new_via_cli(self):
        with tempfile.TemporaryDirectory() as d:
            code = main(["new", "ubuntu-application", "demo", "--dir", d, "--no-git"])
            self.assertEqual(code, 0)
            self.assertTrue((Path(d) / "demo" / "demo" / "app.py").is_file())

    def test_error_returns_1(self):
        with tempfile.TemporaryDirectory() as d:
            code = main(["new", "nope", "demo", "--dir", d])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
