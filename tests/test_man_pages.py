# SPDX-License-Identifier: GPL-3.0-or-later
"""Check that translated manual pages cover the same commands as the English one."""

import re
import unittest
from pathlib import Path

MAN_DIR = Path(__file__).resolve().parents[1] / "docs" / "man"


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
