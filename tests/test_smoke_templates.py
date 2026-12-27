# SPDX-License-Identifier: GPL-3.0-or-later
import ast
import json
import py_compile
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from quickly.commands.add import add_piece, discover_snippets
from quickly.templates import PACKAGE_DIR
from quickly.commands.package import package_config
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.snippets_core import plan_snippet
from quickly.upgrade_core import problem_in


def _xml_ids(path: Path) -> set[str]:
    tree = ET.parse(path)
    return {
        obj.get("id")
        for obj in tree.iter("object")
        if obj.get("id")
    }


class TemplateSmokeTest(unittest.TestCase):
    def test_ubuntu_application_template_renders_and_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = create_project("ubuntu-application", "smoke-app", tmp, use_git=False)
            self.assertTrue(root.is_dir())

            # no unresolved placeholders in text files
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                self.assertNotIn("{{", text, path)
                self.assertNotIn("}}", text, path)
                # $name/$title/$app_id etc should be substituted
                self.assertNotIn("$title", text, path)
                self.assertNotIn("$pkg", text, path)
                self.assertNotIn("$name", text, path)
                self.assertNotIn("$app_id", text, path)

            # python compiles
            py_files = list(root.rglob("*.py"))
            self.assertTrue(py_files)
            for py in py_files:
                py_compile.compile(str(py), doraise=True)

            # ui xml parses and has expected ids
            ui_main = root / "src" / "smoke_app" / "ui" / "main.ui"
            ui_about = root / "src" / "smoke_app" / "ui" / "about.ui"
            for ui in (ui_main, ui_about):
                ET.parse(ui)
            self.assertIn("content", _xml_ids(ui_main))
            self.assertIn("hello_label", _xml_ids(ui_main))
            self.assertIn("hello_button", _xml_ids(ui_main))
            self.assertIn("about_dialog", _xml_ids(ui_about))

            # key source safety/structure
            window = (root / "src" / "smoke_app" / "window.py").read_text(encoding="utf-8")
            about = (root / "src" / "smoke_app" / "about.py").read_text(encoding="utf-8")
            app = (root / "src" / "smoke_app" / "app.py").read_text(encoding="utf-8")
            self.assertIn("if not isinstance(content, Gtk.Widget):", window)
            self.assertIn("if not isinstance(hello_label, Gtk.Label):", window)
            self.assertIn("if not isinstance(hello_button, Gtk.Button):", window)
            self.assertIn("if not isinstance(dialog, Gtk.AboutDialog):", about)
            self.assertIn("dialog.set_version(__version__)", about)
            self.assertIn("def main()", app)

            # metadata
            meta = json.loads((root / "quickly.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["name"], "smoke-app")
            self.assertEqual(meta["pkg"], "smoke_app")

    def test_special_characters_in_metadata(self):
        metadata = {
            "author": "Matti \"Masa\" O'Neil \\ Åke",
            "website": "https://example.com/?a=1&b='2'",
            "description": "Notes & <lists> \"quoted\" $name",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = create_project("ubuntu-application", "smoke-app", tmp, use_git=False, **metadata)
            project = load_project(root)
            for key, value in metadata.items():
                self.assertEqual(project[key], value)
            config = package_config(root, project, "Dev <dev@example.com>")
            self.assertEqual(config.description, metadata["description"])
            package = root / "src" / "smoke_app"

            def check_about():
                tree = ast.parse((package / "about.py").read_text(encoding="utf-8"))
                strings = {node.value for node in ast.walk(tree)
                           if isinstance(node, ast.Constant) and isinstance(node.value, str)}
                self.assertIn(metadata["author"], strings)
                self.assertIn(metadata["website"], strings)
                comments = ET.parse(package / "ui" / "about.ui").find(".//property[@name='comments']")
                self.assertEqual(comments.text, metadata["description"])

            check_about()
            (package / "about.py").unlink()
            (package / "ui" / "about.ui").unlink()
            add_piece(root, project, "about")
            check_about()

    def test_control_characters_in_metadata_are_rejected_before_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            for field in ("author", "website", "description"):
                with self.subTest(field), self.assertRaisesRegex(QuicklyError, f"invalid {field}"):
                    create_project("ubuntu-application", "smoke-app", tmp, use_git=False, **{field: "a\nb"})
            self.assertFalse((Path(tmp) / "smoke-app").exists())

    def test_ubuntu_application_template_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            create_project("ubuntu-application", "smoke-app", tmp, use_git=False)
            with self.assertRaises(QuicklyError):
                create_project("ubuntu-application", "smoke-app", tmp, use_git=False)


BUNDLED = sorted(path.name for path in (PACKAGE_DIR / "templates").iterdir() if path.is_dir())


class SnippetCatalogTest(unittest.TestCase):
    def test_every_snippet_meets_the_same_rules(self):
        snippets = [snippet for template in BUNDLED for snippet in discover_snippets(template)]
        self.assertEqual({snippet.template for snippet in snippets}, set(BUNDLED))
        for snippet in snippets:
            with self.subTest(snippet.name, template=snippet.template), tempfile.TemporaryDirectory() as tmp:
                root = create_project(snippet.template, "smoke-app", tmp, use_git=False, license_identifier="MIT")
                project = load_project(root)
                if (snippet.template, snippet.name) == ("ubuntu-application", "about"):  # New projects already have it.
                    for name in ("about.py", "ui/about.ui"):
                        (root / "src/smoke_app" / name).unlink()
                item = "my-item" if snippet.requires_item else None
                if (snippet.template, snippet.name) == ("python-library", "test"):
                    with self.assertRaisesRegex(QuicklyError, "needs the file"):
                        add_piece(root, project, snippet.name, item)
                    add_piece(root, project, "module", item)
                plan = plan_snippet(root, project, snippet.name, item)
                self.assertNotEqual(plan.wired, False, plan.wiring_problem)
                self.assertEqual(plan.wired, True if snippet.manifest.get("operations") else None)
                entry = root / "smoke-app.desktop"
                files, _ = add_piece(root, project, snippet.name, item)
                if snippet.name == "desktop-entry":
                    self.assertIn("\nComment=Smoke App is a GTK 4 application.\nKeywords=Smoke App;\n", entry.read_text())
                    if shutil.which("desktop-file-validate"):
                        subprocess.run(["desktop-file-validate", entry], check=True)
                self.assertTrue(files or plan.wired)
                for path in plan.updates:
                    self.assertNotIn("$", path.read_text(encoding="utf-8"), path)
                    self.assertEqual(problem_in(path.name, path.read_bytes()), "")
                for path in files:
                    text = path.read_text(encoding="utf-8")
                    if path.suffix in (".py", ".ui"):
                        self.assertIn("SPDX-License-Identifier: MIT", text)
                    for leftover in ("$", "{{", "GPL-3.0", "Quickly template source"):
                        self.assertNotIn(leftover, text, path)
                    if path.suffix == ".py":
                        ast.parse(text)
                    else:
                        ET.parse(path)
                with self.assertRaisesRegex(QuicklyError, "refusing to overwrite|already in the project"):
                    add_piece(root, project, snippet.name, item)


class SnippetSmokeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = create_project("ubuntu-application", "smoke-app", self._tmp.name, use_git=False)
        self.project = load_project(self.root)

    def test_window_snippet_render_xml_compile_and_no_overwrite(self):
        files, variables = add_piece(self.root, self.project, "window", "prefs-dialog")
        self.assertEqual(len(files), 2)
        py = self.root / "src" / "smoke_app" / "prefs_dialog_window.py"
        ui = self.root / "src" / "smoke_app" / "ui" / "prefs_dialog.ui"

        # render/substitution
        for path in (py, ui):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("$", text, path)
            self.assertNotIn("{{", text, path)
        self.assertIn("class PrefsDialogWindow(Gtk.Window)", py.read_text(encoding="utf-8"))
        self.assertIn('self.set_title(_("Prefs Dialog"))', py.read_text(encoding="utf-8"))
        self.assertIn("if not isinstance(content, Gtk.Widget):", py.read_text(encoding="utf-8"))

        # compile + xml ids
        py_compile.compile(str(py), doraise=True)
        ET.parse(ui)
        ids = _xml_ids(ui)
        self.assertIn("content", ids)
        self.assertIn("title_label", ids)

        # idempotence / no overwrite
        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "window", "prefs-dialog")
        self.assertEqual(variables["item_class"], "PrefsDialog")

    def test_about_snippet_render_xml_compile_and_no_overwrite(self):
        # remove default about to test snippet
        for rel in ["src/smoke_app/about.py", "src/smoke_app/ui/about.ui"]:
            (self.root / rel).unlink()
        files, _ = add_piece(self.root, self.project, "about")
        self.assertEqual(len(files), 2)
        py = self.root / "src" / "smoke_app" / "about.py"
        ui = self.root / "src" / "smoke_app" / "ui" / "about.ui"

        for path in (py, ui):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("{{", text, path)
            # all known placeholders rendered
            for token in ("$title", "$pkg", "$name", "$app_id", "$description", "$author", "$website", "$year"):
                self.assertNotIn(token, text, path)

        source = py.read_text(encoding="utf-8")
        self.assertIn("def create_about_dialog", source)
        self.assertIn("dialog.set_version(__version__)", source)
        self.assertIn("if not isinstance(dialog, Gtk.AboutDialog):", source)

        py_compile.compile(str(py), doraise=True)
        ET.parse(ui)
        self.assertIn("about_dialog", _xml_ids(ui))
        ui_text = ui.read_text(encoding="utf-8")
        self.assertIn("Smoke App", ui_text)
        self.assertIn("org.example.SmokeApp", ui_text)

        with self.assertRaises(QuicklyError):
            add_piece(self.root, self.project, "about")
