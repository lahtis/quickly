# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for snippets that connect themselves to the project's own files."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.snippets_core import Snippet, add_piece, apply_snippet, plan_snippet

APP = "src/{{pkg}}/app.py"
START = {"operation": "insert", "file": APP, "marker": "quickly:startup", "lines": ["print(\"$word\")"]}
IMPORT = {"operation": "insert", "file": APP, "marker": "quickly:imports", "lines": ["import os", "", "import $item"]}
MANIFEST = {
    "name": "sample", "version": 1, "description": "A sample.", "requires_item": True,
    "operations": [IMPORT, START],
    "vars": {"word": {"default": "$title", "description": "letters only", "pattern": "[A-Za-z\" ]+"}},
    "usage": ["import $item"], "post_notes": ["Always."], "wired_notes": ["Connected."],
}


class WiringTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.root = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        self.project = load_project(self.root)
        self.app = self.root / "src/my_app/app.py"
        self.path = self.tmp / "sample"
        (self.path / "src/{{pkg}}").mkdir(parents=True)
        (self.path / "src/{{pkg}}/{{item}}.py").write_text('WORD = "$word"\n')
        self.use(MANIFEST)

    def use(self, manifest):
        patcher = mock.patch("quickly.snippets_core.get_snippet", return_value=Snippet(
            "sample", "ubuntu-application", self.path, manifest))
        patcher.start()
        self.addCleanup(patcher.stop)

    def snapshot(self):
        return {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def cli(self, *arguments):
        with mock.patch("quickly.commands.add.find_project_root", return_value=self.root), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            code = main(["add", "sample", *arguments])
        return code, output.getvalue()

    def test_lines_are_inserted_at_the_markers(self):
        before = self.app.read_text()
        code, text = self.cli("extra")
        self.assertEqual(code, 0)
        self.assertIn("Updated src/my_app/app.py\n", text)
        self.assertIn("Connected.\nAlways.\n", text)
        self.assertNotIn("To use it", text)
        self.assertEqual(self.app.read_text(), before.replace(
            "# quickly:imports\n", "import os\n\nimport extra\n# quickly:imports\n").replace(
            "        # quickly:startup\n", '        print("My App")\n        # quickly:startup\n'))
        # The next piece goes after the first one, and the first cannot be added twice.
        self.assertEqual(self.cli("other")[0], 0)
        self.assertLess(self.app.read_text().index("import extra"), self.app.read_text().index("import other"))
        before = self.snapshot()
        self.assertEqual(self.cli("extra", "--dry-run")[1], (
            "Would skip po/POTFILES.in (already lists the files)\n"
            "Would skip src/my_app/app.py (already connected)\n"
            "Conflict: src/my_app/extra.py already exists\n"
            "Nothing would be changed because of the conflicts.\n"))
        self.assertEqual(self.cli("extra", "--json")[0], 1)
        self.assertEqual(self.snapshot(), before)

    def test_project_that_cannot_be_connected_gets_instructions(self):
        original = self.app.read_text()
        for content, reason in (
                (original.replace("        # quickly:startup\n", ""), "'# quickly:startup' is missing from"),
                (original + "# quickly:imports\n", "'# quickly:imports' appears more than once in"),
                (original.replace("super().__init__(", "super().__init__(\n# quickly:startup\n").replace(
                    "        # quickly:startup\n", ""), "the lines do not fit in"),
                (None, "was not found"), (b"\xff", "is not UTF-8 text")):
            with self.subTest(reason):
                if content is None:
                    self.app.unlink()
                elif isinstance(content, bytes):
                    self.app.write_bytes(content)
                else:
                    self.app.write_text(content)
                before = self.snapshot()
                self.assertIn(reason, self.cli("extra", "--dry-run")[1])
                self.assertEqual(self.snapshot(), before)
                result = json.loads(self.cli("extra", "--json")[1])
                self.assertEqual((result["data"]["wired"], result["next_steps"]), (False, ["import extra", "Always."]))
                self.assertIn(reason, result["data"]["wiring_problem"])
                self.assertEqual(result["modified"], [str(self.root / "po/POTFILES.in")])
                after = self.snapshot()
                self.assertEqual({path for path in after if after[path] != before.get(path)},
                                 {self.root / "po/POTFILES.in", self.root / "src/my_app/extra.py"})
                (self.root / "src/my_app/extra.py").unlink()
                (self.root / "po/POTFILES.in").write_bytes(before[self.root / "po/POTFILES.in"])

    def test_link_out_of_the_project_is_not_changed(self):
        outside = self.tmp / "outside.py"
        outside.write_text(self.app.read_text())
        self.app.unlink()
        self.app.symlink_to(outside)
        before = outside.read_text()
        self.assertFalse(json.loads(self.cli("extra", "--json")[1])["data"]["wired"])
        self.assertEqual(outside.read_text(), before)

    def test_no_wire_and_line_endings(self):
        before = self.app.read_bytes()
        self.assertIn("To use it:\n  import extra\nAlways.\n", self.cli("extra", "--no-wire")[1])
        self.assertEqual(self.app.read_bytes(), before)
        self.app.write_bytes(before.replace(b"\n", b"\r\n"))
        self.assertEqual(self.cli("other")[0], 0)
        content = self.app.read_bytes()
        self.assertIn(b"import other\r\n", content)
        self.assertEqual(content.count(b"\n"), content.count(b"\r\n"))

    def test_failure_restores_connected_files(self):
        before = self.snapshot()
        write_bytes = Path.write_bytes
        failed = []

        def fail(path, content):
            if path.name == "app.py" and not failed:
                failed.append(path)
                write_bytes(path, content[:5])
                raise OSError("disk full")
            return write_bytes(path, content)

        with mock.patch.object(Path, "write_bytes", autospec=True, side_effect=fail):
            code, text = self.cli("extra", "--json")
        self.assertEqual((code, json.loads(text)["status"]), (1, "error"))
        self.assertEqual(self.snapshot(), before)
        plan = plan_snippet(self.root, self.project, "sample", "extra")
        self.app.write_text(self.app.read_text() + "# My edit\n")
        before = self.snapshot()
        with self.assertRaisesRegex(QuicklyError, "changed after the addition was planned"):
            apply_snippet(plan)
        self.assertEqual(self.snapshot(), before)

    def test_values(self):
        self.assertEqual(self.cli("extra", "--set", 'word=Say "hi"')[0], 0)
        self.assertIn('print("Say \\"hi\\"")', self.app.read_text())
        self.assertEqual((self.root / "src/my_app/extra.py").read_text(), 'WORD = "Say \\"hi\\""\n')
        self.assertIn("word  letters only (now: My App)", self.cli("--help")[1])
        for value, message in (("word=1", "invalid value for 'word': letters only"), ("word", "use --set NAME=VALUE"),
                               ("other=x", "Available: word"), ("word=a\nb", "single line")):
            code, text = self.cli("another", "--json", "--set", value)
            self.assertEqual(code, 1)
            self.assertIn(message, json.loads(text)["message"])

    def test_requirements(self):
        self.use({**MANIFEST, "requires": ["src/{{pkg}}/missing.py"]})
        with self.assertRaisesRegex(QuicklyError, "needs the file src/my_app/missing.py"):
            add_piece(self.root, self.project, "sample", "extra")

    def test_snippet_that_only_changes_files(self):
        (self.path / "src/{{pkg}}/{{item}}.py").unlink()
        self.use({**MANIFEST, "operations": [START]})
        self.assertIn("Would update src/my_app/app.py\n", self.cli("extra", "--dry-run")[1])
        self.assertEqual(self.cli("extra")[0], 0)
        before = self.snapshot()
        self.assertEqual(self.cli("extra", "--dry-run"), (1, (
            "Would skip src/my_app/app.py (already connected)\nNothing to do: 'sample' is already in the project.\n")))
        self.assertIn("already in the project", json.loads(self.cli("extra", "--json")[1])["message"])
        self.assertEqual(self.snapshot(), before)

    def test_invalid_manifests_are_reported(self):
        for change, message in (
                ({"operations": {}}, "must be a list"), ({"operations": [{"operation": "delete"}]}, "only supported"),
                ({"operations": [{**START, "marker": "import gi"}]}, "'insert' needs"),
                ({"operations": [{**START, "lines": []}]}, "'insert' needs"), ({"requires": "x"}, "list of files"),
                ({"vars": []}, "must be an object"), ({"vars": {"Bad": {}}}, "invalid variable 'Bad'"),
                ({"vars": {"word": {"pattern": "("}}}, "invalid pattern"),
                ({"vars": {"name": {}}}, "already a variable")):
            with self.subTest(message, change=change):
                self.use({**MANIFEST, **change})
                with self.assertRaisesRegex(QuicklyError, message):
                    plan_snippet(self.root, self.project, "sample", "extra")


if __name__ == "__main__":
    unittest.main()
