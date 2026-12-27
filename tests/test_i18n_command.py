# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.commands.new import create_project


@unittest.skipUnless(shutil.which("msgfmt"), "msgfmt required")
class I18nCommandTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.root = create_project("ubuntu-application", "my-app", self.parent, use_git=False)
        self.env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))

    def cli(self, *args, cwd=None, env=None):
        return subprocess.run(
            [sys.executable, "-m", "quickly", *args], cwd=cwd or self.root,
            env=env or self.env, capture_output=True, text=True, timeout=15,
        )

    def write_po(self, lang="fi"):
        po = self.root / "po" / f"{lang}.po"
        po.write_text(
            'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n'
            f'"Language: {lang}\\n"\n\nmsgid "Click me"\nmsgstr "Napsauta"\n',
            encoding="utf-8",
        )
        (self.root / "po" / "LINGUAS").write_text(lang + "\n", encoding="utf-8")

    def test_compile_creates_mo(self):
        self.write_po()
        result = self.cli("i18n", "compile")
        self.assertEqual(result.returncode, 0, result.stderr)
        mo = self.root / "po" / "locale" / "fi" / "LC_MESSAGES" / "my_app.mo"
        self.assertTrue(mo.is_file())
        self.assertIn("Compiled po/locale/fi/LC_MESSAGES/my_app.mo", result.stdout)

    def test_compile_dry_run(self):
        self.write_po()
        result = self.cli("i18n", "compile", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / "po" / "locale").exists())
        self.assertIn("Would compile", result.stdout)

    def test_compile_json(self):
        self.write_po()
        result = self.cli("--json", "i18n", "compile")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["data"]["languages"], ["fi"])
        self.assertEqual(len(data["created"]), 1)

    def test_missing_po_file(self):
        (self.root / "po" / "LINGUAS").write_text("fi\n", encoding="utf-8")
        result = self.cli("i18n", "compile")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("translation file not found", result.stderr)

    def test_missing_msgfmt(self):
        self.write_po()
        from quickly.commands.i18n import compile_catalogs
        from quickly.project import load_project
        with mock.patch("quickly.commands.i18n.shutil.which", return_value=None):
            with self.assertRaises(Exception) as err:
                compile_catalogs(self.root, load_project(self.root))
        self.assertIn("msgfmt not found", str(err.exception))

    def test_no_languages(self):
        result = self.cli("i18n", "compile")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no translation languages found", result.stderr)

    def test_compile_specific_lang(self):
        self.write_po("fi")
        (self.root / "po" / "sv.po").write_text((self.root / "po" / "fi.po").read_text(), encoding="utf-8")
        result = self.cli("i18n", "compile", "--lang", "fi")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "po" / "locale" / "fi" / "LC_MESSAGES" / "my_app.mo").is_file())
        self.assertFalse((self.root / "po" / "locale" / "sv" / "LC_MESSAGES" / "my_app.mo").exists())

    def test_compile_discovers_po_files_without_linguas(self):
        po = self.root / "po" / "fi.po"
        po.write_text(
            'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n'
            '"Language: fi\\n"\n\nmsgid "Click me"\nmsgstr "Napsauta"\n',
            encoding="utf-8",
        )
        linguas = self.root / "po" / "LINGUAS"
        if linguas.exists():
            linguas.unlink()
        result = self.cli("i18n", "compile")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "po" / "locale" / "fi" / "LC_MESSAGES" / "my_app.mo").is_file())

    def test_compile_linguas_ignores_comments_and_blanks(self):
        self.write_po("fi")
        (self.root / "po" / "LINGUAS").write_text("# comment\n\nfi\n  \n", encoding="utf-8")
        result = self.cli("i18n", "compile")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_compile_dry_run_json(self):
        self.write_po()
        result = self.cli("--json", "i18n", "compile", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["data"]["dry_run"])
        self.assertEqual(data["created"], [])


class I18nCommandNoMsgfmtTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.root = create_project("ubuntu-application", "my-app", self.parent, use_git=False)
        self.env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))

    def cli(self, *args, cwd=None, env=None):
        return subprocess.run(
            [sys.executable, "-m", "quickly", *args], cwd=cwd or self.root,
            env=env or self.env, capture_output=True, text=True, timeout=15,
        )

    def test_usage_without_subcommand(self):
        result = self.cli("i18n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage: quickly i18n compile", result.stderr)

    def test_no_po_directory(self):
        shutil.rmtree(self.root / "po")
        result = self.cli("i18n", "compile")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no po/ directory found", result.stderr)

    def test_msgfmt_failure(self):
        po = self.root / "po" / "fi.po"
        po.write_text("not valid po", encoding="utf-8")
        (self.root / "po" / "LINGUAS").write_text("fi\n", encoding="utf-8")
        from quickly.commands.i18n import compile_catalogs
        from quickly.project import load_project
        fake = mock.Mock(returncode=1, stderr="bad po", stdout="")
        with mock.patch("quickly.commands.i18n.shutil.which", return_value="/usr/bin/msgfmt"):
            with mock.patch("quickly.commands.i18n.subprocess.run", return_value=fake) as run:
                with self.assertRaises(Exception) as err:
                    compile_catalogs(self.root, load_project(self.root))
        self.assertIn("msgfmt failed for fi.po", str(err.exception))
        run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
