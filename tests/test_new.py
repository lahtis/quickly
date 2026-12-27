# SPDX-License-Identifier: GPL-3.0-or-later
import json
import py_compile
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.new import create_project, make_variables
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.snippets_core import add_piece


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
            "src/my_app/__init__.py",
            "src/my_app/__main__.py",
            "src/my_app/app.py",
            "src/my_app/window.py",
            "src/my_app/about.py",
            "src/my_app/i18n.py",
            "src/my_app/ui/main.ui",
            "src/my_app/ui/about.ui",
            "po/POTFILES.in",
            "po/LINGUAS",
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
        ET.parse(p / "src/my_app/ui/main.ui")

    @unittest.skipUnless(shutil.which("git"), "git is required")
    def test_environment_files_are_ignored_by_git(self):
        project = create_project("ubuntu-application", "my-app", self.tmp)
        for name in (".env", ".env.local", ".env.example"):
            (project / name).write_text("SECRET=1\n")
        status = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=project,
                                capture_output=True, text=True, check=True).stdout
        self.assertEqual([line for line in status.splitlines() if ".env" in line], ["?? .env.example"])

    def test_application_id(self):
        project = create_project("ubuntu-application", "my-app", self.tmp, use_git=False, app_id="fi.example.Notes")
        package = project / "src" / "my_app"
        self.assertIn('application_id="fi.example.Notes"', (package / "app.py").read_text())
        self.assertEqual(load_project(project)["app_id"], "fi.example.Notes")
        for name in ("about.py", "ui/about.ui"):
            (package / name).unlink()
        add_piece(project, load_project(project), "about")
        self.assertIn(">fi.example.Notes<", (package / "ui/about.ui").read_text())
        for bad in ("notes", "fi..Notes", "fi.1example.Notes", "fi.example.No tes", ".fi.Notes", "a." + "b" * 255):
            with self.subTest(bad), self.assertRaisesRegex(QuicklyError, "invalid application ID"):
                create_project("ubuntu-application", "other-app", self.tmp, use_git=False, app_id=bad)
        self.assertFalse((Path(self.tmp) / "other-app").exists())

    def test_unusable_project_names_are_rejected_before_creation(self):
        for name, reason in (("a", "two characters"), ("class", "reserved word"), ("signal", "hide a Python module"),
                             ("gi", "hide a Python module"), ("concurrent", "hide a Python module")):
            with self.subTest(name), self.assertRaisesRegex(QuicklyError, reason):
                create_project("ubuntu-application", name, self.tmp, use_git=False)
            self.assertFalse((Path(self.tmp) / name).exists())
        for name in ("signal-app", "my-class", "ab"):
            with self.subTest(name):
                self.assertTrue(create_project("ubuntu-application", name, self.tmp, use_git=False).is_dir())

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
        for path in (project / "src" / "my_app").rglob("*"):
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

    @unittest.skipUnless(shutil.which("git"), "git is required")
    def test_initializes_git_by_default(self):
        project = create_project("ubuntu-application", "my-app", self.tmp)
        self.assertTrue((project / ".git").is_dir())

    def test_git_is_optional_and_missing_git_is_reported(self):
        with patch("quickly.commands.new.shutil.which", return_value=None):
            with self.assertRaisesRegex(QuicklyError, "--no-git"):
                create_project("ubuntu-application", "my-app", self.tmp)
            self.assertFalse((self.tmp / "my-app").exists())
            project = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
            self.assertFalse((project / ".git").exists())

    def test_failed_git_init_keeps_project_files(self):
        with patch("quickly.commands.new.shutil.which", return_value="git"), patch(
            "quickly.commands.new.subprocess.run"
        ) as run:
            run.return_value.returncode = 1
            run.return_value.stderr = "initialization failed"
            with self.assertRaisesRegex(QuicklyError, "git init failed"):
                create_project("ubuntu-application", "my-app", self.tmp)
        self.assertTrue((self.tmp / "my-app/quickly.json").is_file())

    def test_git_root_verification_failure_is_reported(self):
        with patch("quickly.commands.new.shutil.which", return_value="git"), patch(
            "quickly.commands.new.subprocess.run"
        ) as run:
            run.return_value.returncode = 0
            run.return_value.stdout = str(self.tmp)
            with self.assertRaisesRegex(QuicklyError, "verification failed"):
                create_project("ubuntu-application", "my-app", self.tmp)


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
            self.assertTrue((Path(d) / "demo" / "src" / "demo" / "app.py").is_file())

    def test_error_returns_1(self):
        with tempfile.TemporaryDirectory() as d:
            code = main(["new", "nope", "demo", "--dir", d])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
