# SPDX-License-Identifier: GPL-3.0-or-later
"""Check that the manual pages and command guides cover every command, option, and snippet."""

import argparse
import re
import unittest
from pathlib import Path

from quickly.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
MAN_DIR = ROOT / "docs" / "man"


def commands(parser, name=""):
    """Return the options of each command."""
    result = {name: {option for action in parser._actions for option in action.option_strings if option.startswith("--")}}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for child, child_parser in action.choices.items():
                result.update(commands(child_parser, f"{name} {child}".strip()))
    return result


def documented(path):
    """Return the untranslated names that a manual page documents."""
    text = path.read_text(encoding="utf-8").replace("\\-", "-")
    bold = "\n".join(re.findall(r"^\.BR? (.*)$", text, re.MULTILINE))
    return {
        "entries": re.findall(r"^\.TP\n\.BR? ([\w.-]+)", text, re.MULTILINE),
        "options": set(re.findall(r"--[a-z][a-z-]*", text)),
        "features": set(re.findall(r"\badd ([a-z][a-z-]*)", bold)),
        "templates": set(re.findall(r"^([a-z]+-[a-z]+)\b", bold, re.MULTILINE)),
    }


class ManPageTests(unittest.TestCase):
    def test_every_command_option_and_snippet_is_documented(self):
        snippets = {path.parent.name for path in (ROOT / "quickly" / "snippets").glob("*/*/snippet.json")}
        templates = {path.parent.name for path in (ROOT / "quickly" / "templates").glob("*/quickly.json")}
        self.assertTrue(snippets and templates)
        page = documented(MAN_DIR / "quickly.1")
        self.assertEqual(page["features"], snippets)
        self.assertLessEqual(templates, page["templates"])
        for path in (MAN_DIR / "quickly.1", ROOT / "docs/en/commands.md", ROOT / "docs/fi/commands.md"):
            text = path.read_text(encoding="utf-8").replace("\\-", "-")
            for command, options in commands(build_parser()).items():
                for name in {command, *options}:
                    with self.subTest(page=path.relative_to(ROOT), command=command, name=name):
                        self.assertRegex(text, re.escape(name) + r"(?![\w-])")
            for snippet in snippets:
                with self.subTest(page=path.relative_to(ROOT), snippet=snippet):
                    self.assertRegex(text, rf"\badd {re.escape(snippet)}(?![\w-])")

    def test_translations_match_the_english_page(self):
        english = documented(MAN_DIR / "quickly.1")
        self.assertIn("upgrade", english["entries"])
        self.assertIn("preferences", english["features"])
        self.assertIn("ubuntu-cli", english["templates"])
        pages = sorted(MAN_DIR.glob("*/man1/quickly.1"))
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(language=page.parts[-3]):
                self.assertEqual(documented(page), english)


if __name__ == "__main__":
    unittest.main()
