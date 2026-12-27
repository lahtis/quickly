# SPDX-License-Identifier: GPL-3.0-or-later
"""Check 'quickly snippet' output and errors."""

import contextlib
import io
import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from quickly.cli import main
from quickly.commands import snippet
from quickly.commands.new import create_project
from quickly.errors import QuicklyError


class SnippetCommandTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", self.temp.name, use_git=False)
        patcher = mock.patch("quickly.commands.snippet.find_project_root", return_value=self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def cli(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["snippet", *arguments]), 0)
        return output.getvalue()

    def test_list_shows_descriptions(self):
        listed = self.cli("list")
        for line in ("about - Add an About dialog.\n", "window - Add a new application window.\n"):
            self.assertIn(line, listed)
        self.assertEqual(self.cli(), listed)

    def test_json_describes_each_snippet(self):
        data = json.loads(self.cli("list", "--json"))["data"]
        self.assertEqual(data["template"], "ubuntu-application")
        needs_name = {item["name"]: item["requires_item"] for item in data["snippets"]}
        self.assertFalse(needs_name["about"])
        self.assertTrue(needs_name["window"])

    def test_template_without_snippets(self):
        metadata = self.root / "quickly.json"
        metadata.write_text(json.dumps({"name": "my-app", "pkg": "my_app", "template": "other"}), encoding="utf-8")
        self.assertEqual(self.cli("list"), "No snippets available for template 'other'.\n")
        self.assertEqual(json.loads(self.cli("--json"))["data"]["snippets"], [])

    def test_unknown_subcommand_is_rejected(self):
        with self.assertRaisesRegex(QuicklyError, "usage: quickly snippet list"):
            snippet.run(SimpleNamespace(snippet_command="remove"))


if __name__ == "__main__":
    unittest.main()
