# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
import py_compile
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands.add import add_piece, make_item_variables
from quickly.commands.license import set_project_license
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.snippets_core import apply_snippet, discover_snippets, plan_snippet, variables_for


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

    def snapshot(self):
        return {path.relative_to(self.root): path.read_bytes() if path.is_file() else None
                for path in self.root.rglob("*")}

    def cli(self, *arguments):
        with mock.patch("quickly.commands.add.find_project_root", return_value=self.root), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            code = main(["add", *arguments])
        return code, output.getvalue()

    def test_dry_run_matches_the_real_change_and_writes_nothing(self):
        before = self.snapshot()
        code, text = self.cli("window", "settings", "--dry-run")
        self.assertEqual((code, text), (0, "Would create src/my_app/ui/settings.ui\n"
                                           "Would create src/my_app/settings_window.py\n"
                                           "Would update po/POTFILES.in\n"
                                           "Would update src/my_app/app.py\n"
                                           "Would update src/my_app/window.py\n"))
        planned = json.loads(self.cli("window", "settings", "--dry-run", "--json")[1])
        self.assertEqual((planned["created"], planned["modified"]), ([], []))
        self.assertEqual(self.snapshot(), before)
        result = json.loads(self.cli("window", "settings", "--json")[1])
        self.assertEqual(result["created"], planned["data"]["planned_outputs"])
        self.assertEqual(result["modified"], planned["data"]["planned_updates"])
        # A repeated addition is refused, also in a preview, and changes nothing.
        before = self.snapshot()
        self.assertEqual(self.cli("window", "settings", "--dry-run", "--json")[0], 1)
        self.assertEqual(self.cli("window", "settings", "--json")[0], 1)
        self.assertEqual(self.snapshot(), before)

    def test_preview_lists_conflicts_and_skipped_files(self):
        ui = self.root / "src/my_app/ui/about.ui"
        ui.unlink()
        before = self.snapshot()
        self.assertEqual(self.cli("about", "--dry-run"), (1, (
            "Would create src/my_app/ui/about.ui\n"
            "Would skip po/POTFILES.in (already lists the files)\n"
            "Conflict: src/my_app/about.py already exists\n"
            "Nothing would be changed because of the conflicts.\n")))
        code, text = self.cli("about", "--dry-run", "--json")
        result = json.loads(text)
        self.assertEqual((code, result["status"]), (1, "error"))
        self.assertIn("refusing to overwrite existing files: src/my_app/about.py", result["message"])
        self.assertEqual(result["data"]["planned_outputs"], [str(ui)])
        self.assertEqual(result["data"]["skipped"], [str(self.root / "po/POTFILES.in")])
        self.assertEqual(result["data"]["conflicts"], [str(self.root / "src/my_app/about.py")])
        self.assertEqual(self.cli("about")[0], 1)
        self.assertEqual(self.snapshot(), before)

    def test_desktop_entry(self):
        entry = self.root / "my-app.desktop"
        original = entry.read_text()
        self.project["description"] = "Opens C:\\temp & more"
        (self.root / "quickly.json").write_text(json.dumps(self.project))
        self.assertEqual(self.cli("desktop-entry", "--set", "keywords=notes;text;")[0], 0)
        self.assertIn("\nComment=Opens C:\\\\temp & more\nKeywords=notes;text;\n", entry.read_text())
        self.assertIn(f"\nStartupWMClass={self.project['app_id']}\n", entry.read_text())
        self.assertEqual(self.cli("desktop-entry", "--set", "keywords=notes")[0], 1)
        # An entry that the user already described is left alone.
        entry.write_text(original.replace("Terminal", "Comment=Mine\nTerminal"))
        text = self.cli("desktop-entry")[1]
        self.assertIn("Not connected automatically: my-app.desktop already contains Comment=", text)
        self.assertNotIn("Keywords", entry.read_text())
        entry.unlink()
        self.assertIn("needs the file", json.loads(self.cli("desktop-entry", "--json")[1])["message"])

    def test_catalog_is_shown_without_a_snippet_name(self):
        text = self.cli()[1]
        self.assertEqual(self.cli("--list")[1], text)
        for snippet in discover_snippets("ubuntu-application"):
            self.assertIn(f"{snippet.name} - {snippet.description}\n", text)
        listed = json.loads(self.cli("--json")[1])["data"]["snippets"]
        self.assertEqual([item["name"] for item in listed],
                         [snippet.name for snippet in discover_snippets("ubuntu-application")])

    def test_errors_are_reported_as_json_and_change_nothing(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        before = self.snapshot()

        def failure(*arguments):
            code, text = self.cli(*arguments, "--json")
            result = json.loads(text)
            self.assertEqual((code, result["status"], result["created"], result["modified"]), (1, "error", [], []))
            return result["message"]

        self.assertIn("Available: about", failure("banana"))
        with mock.patch("quickly.snippets_core.render_file", side_effect=[None, OSError("disk full")]):
            self.assertIn("disk full", failure("window", "settings"))
        self.assertEqual(self.snapshot(), before)
        (self.root / "src/linked").symlink_to(outside, target_is_directory=True)
        with mock.patch("quickly.commands.add.load_project", return_value=dict(self.project, pkg="linked")):
            self.assertIn("outside project", failure("window", "settings"))
            self.assertIn("outside project", failure("window", "settings", "--dry-run"))
        self.assertEqual(list(outside.iterdir()), [])

    def test_help_describes_a_snippet(self):
        before = self.snapshot()
        code, text = self.cli("window", "--help")
        self.assertEqual(code, 0)
        for expected in ("usage: quickly add window NAME", "Add a new application window.",
                         "src/my_app/<name>_window.py", "from .<name>_window import <Name>Window"):
            self.assertIn(expected, text)
        data = json.loads(self.cli("window", "settings", "--help", "--json")[1])["data"]
        self.assertEqual(data["files"], ["src/my_app/ui/settings.ui", "src/my_app/settings_window.py"])
        self.assertEqual(data["usage"][1], "SettingsWindow(transient_for=self).present()")
        self.assertIn("usage: quickly add about [", self.cli("about", "-h")[1])
        self.assertEqual(self.snapshot(), before)
        code, text = self.cli("banana", "--help", "--json")
        self.assertEqual(code, 1)
        self.assertIn("Available: about", json.loads(text)["message"])

    def test_general_help_works_outside_a_project(self):
        with contextlib.redirect_stdout(io.StringIO()) as output, \
             mock.patch("quickly.commands.add.find_project_root", side_effect=AssertionError):
            self.assertEqual(main(["add", "--help"]), 0)
        self.assertIn("--dry-run", output.getvalue())

    def test_every_snippet_explains_its_use(self):
        for snippet in discover_snippets("ubuntu-application"):
            with self.subTest(snippet.name):
                self.assertTrue(snippet.description)
                usage, notes, wired_notes = snippet.notes_for(variables_for(
                    self.project, snippet, "sample" if snippet.requires_item else None))
                self.assertTrue(usage)
                self.assertNotIn("$", "".join(usage + notes + wired_notes))

    def test_module_works_and_cannot_use_a_reserved_word(self):
        add_piece(self.root, self.project, "module", "task-list")
        module = runpy.run_path(str(self.root / "src/my_app/task_list.py"))
        tasks = module["TaskList"]()
        self.assertEqual(tasks.add(" Write docs "), "Write docs")
        for bad in ("  ", "Write docs"):
            with self.assertRaises(ValueError):
                tasks.add(bad)
        tasks.remove("Write docs")
        self.assertEqual((tasks.items, module["TaskList"]().items), ([], []))
        before = self.snapshot()
        with self.assertRaisesRegex(QuicklyError, "reserved word"):
            add_piece(self.root, self.project, "module", "class")
        self.assertEqual(self.snapshot(), before)

    def test_generated_test_passes_and_finds_broken_files(self):
        def run_tests(root):
            return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root,
                                  capture_output=True, text=True, check=False)

        potfiles = (self.root / "po/POTFILES.in").read_text()
        set_project_license(self.root, "MIT")
        add_piece(self.root, load_project(self.root), "test")
        self.assertEqual((self.root / "po/POTFILES.in").read_text(), potfiles)  # Tests are not translated.
        set_project_license(self.root, "ISC")
        self.assertIn("SPDX-License-Identifier: ISC", (self.root / "tests/test_app.py").read_text())
        result = run_tests(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 2 tests", result.stderr)
        (self.root / "src/my_app/ui/broken.ui").write_text("<interface>")
        self.assertEqual(run_tests(self.root).returncode, 1)

    def test_failed_addition_is_rolled_back(self):
        shutil.rmtree(self.root / "src" / "my_app" / "ui")
        before = self.snapshot()
        write_bytes = Path.write_bytes

        def fail_once(path, content):
            write_bytes(path, content[:5])
            patcher.stop()
            raise OSError("disk full")

        for target, effect in (("quickly.snippets_core.render_file", [None, OSError("disk full")]),
                               ("quickly.snippets_core.render_file", KeyboardInterrupt())):
            with mock.patch(target, side_effect=effect), self.assertRaises((OSError, KeyboardInterrupt)):
                add_piece(self.root, self.project, "window", "settings")
            self.assertEqual(self.snapshot(), before)
        patcher = mock.patch.object(Path, "write_bytes", autospec=True, side_effect=fail_once)
        patcher.start()
        with self.assertRaisesRegex(OSError, "disk full"):
            add_piece(self.root, self.project, "window", "settings")
        self.assertEqual(self.snapshot(), before)

    def test_file_created_after_planning_is_kept(self):
        plan = plan_snippet(self.root, self.project, "window", "settings")
        late = self.root / "src/my_app/settings_window.py"
        late.write_text("mine")
        with self.assertRaises(FileExistsError):
            apply_snippet(plan)
        self.assertEqual(late.read_text(), "mine")
        self.assertFalse((self.root / "src/my_app/ui/settings.ui").exists())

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
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        process = subprocess.run(
            [sys.executable, "-m", "quickly", "snippet", "list"],
            cwd=self.root, capture_output=True, text=True, env=env,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("window - Add a new application window.", process.stdout)
        self.assertIn("about - Add an About dialog.", process.stdout)

    def test_add_list_flag(self):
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
