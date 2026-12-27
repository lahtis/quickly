# SPDX-License-Identifier: GPL-3.0-or-later
import os
import py_compile
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from quickly.cli import main
from quickly.commands.add import add_piece, make_item_variables
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project


class MakeItemVariablesTest(unittest.TestCase):
    def test_names(self):
        v = make_item_variables("settings-dialog")
        self.assertEqual(v["item"], "settings_dialog")
        self.assertEqual(v["item_class"], "SettingsDialog")
        self.assertEqual(v["item_title"], "Settings Dialog")


class AddTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.root = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        self.project = load_project(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_adds_window_files(self):
        files, _ = add_piece(self.root, self.project, "window", "settings")
        self.assertEqual(len(files), 2)
        py = self.root / "src" / "my_app" / "settings_window.py"
        ui = self.root / "src" / "my_app" / "ui" / "settings.ui"
        self.assertTrue(py.is_file())
        self.assertTrue(ui.is_file())

    def test_generated_files_are_valid_and_filled_in(self):
        add_piece(self.root, self.project, "window", "settings-dialog")
        py = self.root / "src" / "my_app" / "settings_dialog_window.py"
        ui = self.root / "src" / "my_app" / "ui" / "settings_dialog.ui"
        py_compile.compile(str(py), doraise=True, cfile=str(self.tmp / "x.pyc"))
        ET.parse(ui)
        text = py.read_text()
        self.assertIn("class SettingsDialogWindow(Gtk.Window)", text)
        self.assertIn('"settings_dialog.ui"', text)
        for f in (py, ui):
            self.assertNotIn("$", f.read_text(), f)

    def test_new_files_are_translatable(self):
        potfiles = self.root / "po" / "POTFILES.in"
        original = potfiles.read_text()
        potfiles.write_text(original.rstrip("\n"))  # Hand-edited files may lack the last newline.
        add_piece(self.root, self.project, "window", "settings")
        self.assertEqual(potfiles.read_text(),
                         original + "src/my_app/ui/settings.ui\nsrc/my_app/settings_window.py\n")
        window = (self.root / "src/my_app/settings_window.py").read_text()
        self.assertIn('self.set_title(_("Settings"))', window)
        self.assertIn("builder.set_translation_domain(textdomain())", window)

        # The About files are already listed, so restoring them must not add duplicates.
        listed = potfiles.read_text()
        for rel in ["src/my_app/about.py", "src/my_app/ui/about.ui"]:
            (self.root / rel).unlink()
        add_piece(self.root, self.project, "about")
        self.assertEqual(potfiles.read_text(), listed)
        self.assertIn("builder.set_translation_domain(textdomain())",
                      (self.root / "src/my_app/about.py").read_text())

    def test_project_without_translations_stays_without_them(self):
        shutil.rmtree(self.root / "po")
        add_piece(self.root, self.project, "window", "settings")
        self.assertFalse((self.root / "po").exists())

    def test_refuses_to_overwrite(self):
        add_piece(self.root, self.project, "window", "settings")
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "window", "settings")

    def test_refuses_to_write_outside_the_project(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        # A cloned project can contain any package name or symlink.
        with self.assertRaisesRegex(QuicklyError, "outside project"):
            add_piece(self.root, dict(self.project, pkg="../../outside"), "window", "settings")
        (self.root / "src" / "linked").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(QuicklyError, "outside project"):
            add_piece(self.root, dict(self.project, pkg="linked"), "window", "settings")
        self.assertEqual(list(outside.iterdir()), [])

    def test_add_about(self):
        for rel in ["src/my_app/about.py", "src/my_app/ui/about.ui"]:
            (self.root / rel).unlink()
        files, _ = add_piece(self.root, self.project, "about")
        self.assertEqual(len(files), 2)
        source = self.root / "src" / "my_app" / "about.py"
        ui = self.root / "src" / "my_app" / "ui" / "about.ui"
        py_compile.compile(str(source), doraise=True, cfile=str(self.tmp / "about.pyc"))
        dialog = ET.parse(ui).find(".//object[@id='about_dialog']")
        self.assertEqual(dialog.get("class"), "GtkAboutDialog")
        self.assertIn("My App", ui.read_text())
        self.assertIn("dialog.set_version(__version__)", source.read_text())
        self.assertNotIn("GPL-3.0-or-later", source.read_text())
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "about")

    def test_about_respects_project_license(self):
        self.project["license"] = "MIT"
        for rel in ["src/my_app/about.py", "src/my_app/ui/about.ui"]:
            (self.root / rel).unlink()
        files, _ = add_piece(self.root, self.project, "about")
        for path in files:
            self.assertIn("SPDX-License-Identifier: MIT", path.read_text())
            self.assertNotIn("GPL-3.0-or-later", path.read_text())

    def test_snippet_list_cli(self):
        import subprocess, sys
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        process = subprocess.run(
            [sys.executable, "-m", "quickly", "snippet", "list"],
            cwd=self.root, capture_output=True, text=True, env=env,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("window - Add a new application window.", process.stdout)
        self.assertIn("about - Add an About dialog.", process.stdout)

    def test_add_list_flag(self):
        import subprocess, sys
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        process = subprocess.run(
            [sys.executable, "-m", "quickly", "add", "--list"],
            cwd=self.root, capture_output=True, text=True, env=env,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("window", process.stdout)
        self.assertIn("about", process.stdout)

    def test_feature_arguments(self):
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "window")
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "about", "custom")

    def test_about_cli(self):
        for rel in ["src/my_app/about.py", "src/my_app/ui/about.ui"]:
            (self.root / rel).unlink()
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            self.assertEqual(main(["add", "about"]), 0)
        finally:
            os.chdir(cwd)
        self.assertTrue((self.root / "src" / "my_app" / "about.py").is_file())

    def test_unknown_kind_and_bad_name(self):
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "banana", "settings")
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "window", "Bad Name")

    def test_add_via_cli_from_subdirectory(self):
        cwd = os.getcwd()
        os.chdir(self.root / "src" / "my_app" / "ui")
        try:
            code = main(["add", "window", "settings"])
        finally:
            os.chdir(cwd)
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "src" / "my_app" / "settings_window.py").is_file())


if __name__ == "__main__":
    unittest.main()
