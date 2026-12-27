# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Test the library. Run from the project directory:

    python3 -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import $pkg  # noqa: E402
from $pkg import make_slug  # noqa: E402


class SlugTest(unittest.TestCase):
    def test_makes_short_names(self):
        for text, expected in (
            ("Hyvää päivää!", "hyvaa-paivaa"),
            ("  Two   words  ", "two-words"),
            ("Straße 12", "strasse-12"),
            ("already-done", "already-done"),
        ):
            with self.subTest(text):
                self.assertEqual(make_slug(text), expected)

    def test_rejects_text_without_letters_or_digits(self):
        for text in ("", "  ", "!?"):
            with self.subTest(text), self.assertRaises(ValueError):
                make_slug(text)

    def test_public_names_exist(self):
        for name in $pkg.__all__:
            self.assertTrue(hasattr($pkg, name), name)


if __name__ == "__main__":
    unittest.main()
