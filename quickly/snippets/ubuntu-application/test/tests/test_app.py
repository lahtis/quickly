# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Check that the application's files are usable. Run from the project directory:

    python3 -m unittest discover -s tests
"""

import importlib
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" if (ROOT / "src").is_dir() else ROOT
PACKAGE = SOURCE / "$pkg"
sys.path.insert(0, str(SOURCE))

try:
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk  # noqa: F401
except (ImportError, ValueError):
    HAS_GTK = False
else:
    HAS_GTK = True


class ApplicationTest(unittest.TestCase):
    def test_ui_files_are_valid(self):
        files = sorted(PACKAGE.rglob("*.ui"))
        self.assertTrue(files, "no .ui files found")
        for path in files:
            with self.subTest(path.name):
                self.assertEqual(ET.parse(path).getroot().tag, "interface")

    @unittest.skipUnless(HAS_GTK, "GTK 4 is not installed")
    def test_modules_can_be_imported(self):
        for path in sorted(PACKAGE.glob("*.py")):
            if path.stem != "__main__":  # Importing it would start the application.
                with self.subTest(path.stem):
                    importlib.import_module(f"$pkg.{path.stem}")


if __name__ == "__main__":
    unittest.main()
