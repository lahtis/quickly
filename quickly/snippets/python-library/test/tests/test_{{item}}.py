# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Test the $item module."""

import importlib
import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class ${item_class}Test(unittest.TestCase):
    def setUp(self):
        self.module = importlib.import_module("$pkg.$item")

    def test_public_functions_and_classes_are_documented(self):
        public = [value for name, value in vars(self.module).items()
                  if not name.startswith("_") and (inspect.isfunction(value) or inspect.isclass(value))
                  and value.__module__ == self.module.__name__]
        self.assertTrue(public, "the module has no public functions or classes")
        for value in public:
            with self.subTest(value.__name__):
                self.assertTrue((value.__doc__ or "").strip(), "the documentation string is missing")


if __name__ == "__main__":
    unittest.main()
