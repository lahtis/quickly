# SPDX-License-Identifier: GPL-3.0-or-later
"""Update translation files of generated projects with the real gettext tools."""

import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from quickly import i18n_core
from quickly.cli import main
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.snippets_core import add_piece

HEADER = 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Language: fi\\n"\n\n'


class UpdateCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", temp.name, use_git=False)
        self.po = self.root / "po"

    def cli(self, *args):
        out, err = StringIO(), StringIO()
        with mock.patch("quickly.commands.i18n.find_project_root", return_value=self.root):
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["i18n", *args])
        return code, out.getvalue(), err.getvalue()

    def files(self):
        return {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in self.po.rglob("*") if path.is_file()}

    def write_finnish(self, text='msgid "Click me"\nmsgstr "Napsauta"\n'):
        (self.po / "fi.po").write_text(HEADER + text, encoding="utf-8")
        (self.po / "LINGUAS").write_text("fi\n")


@unittest.skipUnless(shutil.which("xgettext") and shutil.which("msgmerge"), "gettext tools required")
class UpdateTest(UpdateCase):
    def test_new_texts_are_merged_and_translations_kept(self):
        self.write_finnish('msgid "Click me"\nmsgstr "Napsauta ääntä"\n')
        code, out, _ = self.cli("update")
        self.assertEqual((code, out), (0, "Created po/my_app.pot\nUpdated po/fi.po\n"))
        text = (self.po / "fi.po").read_text(encoding="utf-8")
        self.assertIn('msgid "Click me"\nmsgstr "Napsauta ääntä"\n', text)
        self.assertIn('msgid "Button clicked!"\nmsgstr ""\n', text)
        add_piece(self.root, load_project(self.root), "window", "note")
        self.assertEqual(self.cli("update")[1], "Updated po/my_app.pot\nUpdated po/fi.po\n")
        text = (self.po / "fi.po").read_text(encoding="utf-8")
        self.assertIn('msgstr "Napsauta ääntä"\n', text)
        self.assertIn('msgid "Note"\n', text)

    def test_unchanged_texts_leave_the_files_alone(self):
        self.write_finnish()
        self.cli("update")
        for path in (self.po / "my_app.pot", self.po / "fi.po"):  # As if the update had been made earlier.
            text = path.read_text(encoding="utf-8")
            path.write_text(i18n_core.re.sub(r"POT-Creation-Date: \d+", "POT-Creation-Date: 2001", text))
        source = self.root / "src/my_app/window.py"
        source.write_text("# A new line moves every text.\n" + source.read_text())
        pyproject = self.root / "pyproject.toml"
        pyproject.write_text(pyproject.read_text().replace('version = "0.1.0"', 'version = "0.2.0"'))
        before = self.files()
        self.assertEqual(self.cli("update")[:2], (0, "The translation files are up to date.\n"))
        self.assertEqual(self.files(), before)

    def test_template_header(self):
        self.write_finnish()
        # ASCII-only sources still need a UTF-8 template.
        (self.root / "only.py").write_text('_("Plain")\n')
        (self.po / "POTFILES.in").write_text("# comment\nonly.py\n")
        self.cli("update")
        text = (self.po / "my_app.pot").read_text()
        self.assertIn('"Project-Id-Version: my-app 0.1.0\\n"', text)
        self.assertIn("charset=UTF-8", text)
        self.assertIn("#: only.py\n", text)

    def test_dry_run_and_json(self):
        self.write_finnish()
        before = self.files()
        code, out, _ = self.cli("update", "--dry-run")
        self.assertEqual((code, out), (0, "Would create po/my_app.pot\nWould update po/fi.po\n"))
        result = json.loads(self.cli("update", "--dry-run", "--json")[1])
        self.assertEqual((result["created"], result["modified"]), ([], []))
        self.assertEqual(result["data"]["planned_outputs"], [str(self.po / "my_app.pot")])
        self.assertEqual(result["data"]["planned_updates"], [str(self.po / "fi.po")])
        self.assertEqual(self.files(), before)
        result = json.loads(self.cli("update", "--json")[1])
        self.assertEqual(result["created"], [str(self.po / "my_app.pot")])
        self.assertEqual(result["modified"], [str(self.po / "fi.po")])
        self.assertEqual((result["data"]["domain"], result["data"]["languages"]), ("my_app", ["fi"]))

    def test_errors_change_nothing(self):
        self.write_finnish()
        (self.po / "sv.po").write_text("not a translation file\n")
        (self.po / "LINGUAS").write_text("fi sv\n")
        before = self.files()
        code, _, err = self.cli("update")
        self.assertEqual((code, self.files()), (1, before))
        self.assertIn("msgmerge failed", err)
        (self.po / "LINGUAS").write_text("../fi\n")
        self.assertIn("invalid language code '../fi'", self.cli("update")[2])
        (self.po / "LINGUAS").write_text("fi\n")
        (self.po / "POTFILES.in").write_text("src/my_app/gone.py\n")
        self.assertIn("lists missing files: src/my_app/gone.py", self.cli("update")[2])
        (self.po / "POTFILES.in").write_text("")
        self.assertIn("lists no source files", self.cli("update")[2])

    def test_failed_write_restores_files(self):
        self.write_finnish()
        before = {path: content for path, (content, _) in self.files().items()}
        plan = i18n_core.plan_update(self.root, load_project(self.root))
        real = Path.write_bytes

        def fail_on_finnish(path, content):
            if path.name == "fi.po" and content != before[path]:
                real(path, content[:20])
                raise OSError("disk full")
            return real(path, content)

        with mock.patch.object(Path, "write_bytes", fail_on_finnish), self.assertRaises(OSError):
            i18n_core.apply_update(plan)
        self.assertEqual({path: content for path, (content, _) in self.files().items()}, before)
        self.write_finnish("")
        with self.assertRaisesRegex(QuicklyError, "changed during the update"):
            i18n_core.apply_update(plan)


class UpdateWithoutToolsTest(UpdateCase):
    def test_missing_tool(self):
        with mock.patch("quickly.i18n_core.shutil.which", return_value=None):
            code, _, err = self.cli("update")
        self.assertEqual(code, 1)
        self.assertIn("xgettext not found. Install gettext tools", err)

    def test_project_without_translations(self):
        shutil.rmtree(self.po)
        self.assertIn("This project has no translations to update", self.cli("update")[2])


if __name__ == "__main__":
    unittest.main()
