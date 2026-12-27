# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Test the program. Run from the project directory:

    python3 -m unittest discover -s tests
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SOURCE))

from $pkg import __version__  # noqa: E402
from $pkg.core import Counts, count_text  # noqa: E402


class CountTest(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_text(""), Counts(0, 0, 0))
        self.assertEqual(count_text("one two\nthree\n"), Counts(2, 3, 14))
        self.assertEqual(count_text("no newline"), Counts(1, 2, 10))


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / "notes.txt"
        self.file.write_text("päivää maailma\n", encoding="utf-8")

    def run_program(self, *arguments, stdin=b""):
        env = dict(os.environ, PYTHONPATH=str(SOURCE))
        return subprocess.run([sys.executable, "-m", "$pkg", *map(str, arguments)],
                              input=stdin, capture_output=True, env=env, check=False)

    def test_counts_files_and_standard_input(self):
        result = self.run_program("count", "--json", self.file, "-", stdin=b"a b")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            {"file": str(self.file), "lines": 1, "words": 2, "characters": 15},
            {"file": "-", "lines": 1, "words": 2, "characters": 3},
        ])
        result = self.run_program("count", stdin=b"a b")
        self.assertEqual(result.stdout.decode().strip(), "-: lines 1, words 2, characters 3")

    def test_reports_bad_files_and_counts_the_rest(self):
        binary = self.file.with_name("binary")
        binary.write_bytes(b"\xff")
        result = self.run_program("count", self.file.with_name("missing"), binary, self.file)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"missing: No such file", result.stderr)
        self.assertIn(b"binary: not UTF-8 text", result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def test_version_and_wrong_usage(self):
        self.assertEqual(self.run_program("--version").stdout.decode().strip(), f"$name {__version__}")
        for arguments in ((), ("unknown",), ("count", "--unknown")):
            result = self.run_program(*arguments)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertIn(b"usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
