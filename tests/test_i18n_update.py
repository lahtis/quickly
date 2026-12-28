# SPDX-License-Identifier: GPL-3.0-or-later
"""Update translation files of generated projects with the real gettext tools."""

import gettext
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

    @staticmethod
    def report(output):
        """Return the output from the statistics on."""
        return output[output.index("fi: "):]

    def files(self):
        return {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in self.po.rglob("*") if path.is_file()}

    def write_finnish(self, text='msgid "Click me"\nmsgstr "Napsauta"\n'):
        (self.po / "fi.po").write_text(HEADER + text, encoding="utf-8")
        (self.po / "LINGUAS").write_text("fi\n")


@unittest.skipUnless(shutil.which("xgettext") and shutil.which("msgmerge"), "gettext tools required")
class UpdateTest(UpdateCase):
    def test_only_useful_gettext_warnings_are_shown(self):
        run = i18n_core.run_gettext

        def noisy(tool, arguments, cwd):
            messages = run(tool, arguments, cwd)
            if tool != "xgettext":
                return messages
            return ("xgettext: warning: a fallback ITS rule file 'gtkbuilder.its' is used; it may not be in sync\n"
                    "xgettext: warning: useful\n")

        with mock.patch.object(i18n_core, "run_gettext", noisy):
            code, _, err = self.cli("update", "--lang", "fi")
        self.assertEqual((code, err), (0, "xgettext: warning: useful\n"))

    def test_new_texts_are_merged_and_translations_kept(self):
        self.write_finnish('msgid "Click me"\nmsgstr "Napsauta ääntä"\n')
        code, out, _ = self.cli("update")
        self.assertEqual((code, out), (0, "Created po/my_app.pot\nUpdated po/fi.po\n" + self.report(out)))
        self.assertIn("fi: 1 translated, 0 to review, ", out)
        text = (self.po / "fi.po").read_text(encoding="utf-8")
        self.assertIn('msgid "Click me"\nmsgstr "Napsauta ääntä"\n', text)
        self.assertIn('msgid "Button clicked!"\nmsgstr ""\n', text)
        add_piece(self.root, load_project(self.root), "window", "note")
        self.assertTrue(self.cli("update")[1].startswith("Updated po/my_app.pot\nUpdated po/fi.po\nfi: 1 translated"))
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
        code, out, _ = self.cli("update")
        self.assertEqual((code, out.splitlines()[0]), (0, "The translation files are up to date."))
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
        self.assertEqual((code, out), (0, "Would create po/my_app.pot\nWould update po/fi.po\n" + self.report(out)))
        result = json.loads(self.cli("update", "--dry-run", "--json")[1])
        self.assertEqual((result["created"], result["modified"]), ([], []))
        self.assertEqual(result["data"]["planned_outputs"], [str(self.po / "my_app.pot")])
        self.assertEqual(result["data"]["planned_updates"], [str(self.po / "fi.po")])
        self.assertEqual(self.files(), before)
        result = json.loads(self.cli("update", "--json")[1])
        self.assertEqual(result["created"], [str(self.po / "my_app.pot")])
        self.assertEqual(result["modified"], [str(self.po / "fi.po")])
        self.assertEqual((result["data"]["domain"], result["data"]["languages"]), ("my_app", ["fi"]))

    def test_new_language_can_be_translated_and_compiled(self):
        self.assertIn("quickly i18n update --lang CODE", self.cli("update")[1])
        code, out, err = self.cli("update", "--lang", "fi")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("Created po/fi.po\nUpdated po/LINGUAS\nfi: 0 translated, 0 to review, "), out)
        self.assertTrue((self.po / "LINGUAS").read_text().endswith("\nfi\n"))
        text = (self.po / "fi.po").read_text(encoding="utf-8")
        self.assertIn('"Project-Id-Version: my-app 0.1.0\\n"', text)
        self.assertIn('"Plural-Forms: nplurals=2; plural=(n != 1);\\n"', text)
        self.assertIn("for my-app package", text.splitlines()[0])
        old = 'msgid "Button clicked!"\nmsgstr ""'
        self.assertIn(old, text)
        (self.po / "fi.po").write_text(text.replace(old, 'msgid "Button clicked!"\nmsgstr "Painettu!"'))
        self.assertEqual(self.cli("compile")[0], 0)
        with (self.po / "locale/fi/LC_MESSAGES/my_app.mo").open("rb") as stream:
            self.assertEqual(gettext.GNUTranslations(stream).gettext("Button clicked!"), "Painettu!")
        before = self.files()
        for arguments in ((), ("--lang", "fi")):
            code, out, _ = self.cli("update", *arguments)
            self.assertTrue(out.startswith("The translation files are up to date.\nfi: 1 translated, "), out)
        self.assertEqual(self.files(), before)

    def test_new_language_keeps_the_others_in_use(self):
        self.write_finnish()
        (self.po / "LINGUAS").write_text("# languages")
        self.cli("update", "--lang", "sv")
        self.assertEqual((self.po / "LINGUAS").read_text(), "# languages\nfi\nsv\n")
        self.assertNotIn("Button", (self.po / "fi.po").read_text())  # --lang leaves the other languages alone.
        # A listed language without a file is started.
        (self.po / "LINGUAS").write_text("fi sv pt_BR\n")
        self.assertIn("Created po/pt_BR.po\n", self.cli("update")[1])

    def test_warnings(self):
        package = self.root / "src/my_app"
        (package / "extra.py").write_text('def label():\n    return _(\n        "Extra")\n')
        (package / "plain.py").write_text('def __init__(name="x"):\n    my_(\'no\')\n')
        (package / "ui/extra.ui").write_text('<interface><property translatable="yes">A</property></interface>')
        code, out, err = self.cli("update", "--lang", "xx", "--json")
        data = json.loads(out)["data"]
        self.assertEqual(code, 0)
        self.assertEqual(err, "".join(f"Warning: {warning}\n" for warning in data["warnings"]))
        self.assertEqual([warning.split()[0] for warning in data["warnings"]],
                         ["'xx'", "src/my_app/extra.py", "src/my_app/ui/extra.ui"])
        self.assertEqual(list(data["statistics"]), ["xx"])
        self.assertEqual(data["statistics"]["xx"]["translated"], 0)
        for language in ("fi", "pt_BR", "sr@latin", "zh_CN"):
            self.assertTrue(i18n_core.known_language(language), language)

    def test_new_projects_list_every_source_with_texts(self):
        project = load_project(self.root)
        for kind, item in (("window", "note"), ("preferences", None), ("treeview", "fruit"), ("help-guide", None)):
            add_piece(self.root, project, kind, item)
        self.assertEqual(i18n_core.unlisted(self.root, project), [])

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
        self.assertIn("invalid language code 'Suomi'", self.cli("update", "--lang", "Suomi")[2])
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
