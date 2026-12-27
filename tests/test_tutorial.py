# SPDX-License-Identifier: GPL-3.0-or-later
"""Check tutorial navigation and project creation without starting GTK."""

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands.tutorial import copy_project
from quickly.errors import QuicklyError


class TutorialTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.output = io.StringIO()

    def tearDown(self):
        self.temp.cleanup()

    def test_temporary_default_and_quit(self):
        temporary = self.root / "temporary"
        temporary.mkdir()
        with mock.patch("quickly.commands.tutorial.tempfile.mkdtemp", return_value=str(temporary)), \
             mock.patch("builtins.input", side_effect=["", "", "", "q"]), \
             contextlib.redirect_stdout(self.output):
            self.assertEqual(main(["tutorial"]), 0)
        project = temporary / "tutorial-app"
        self.assertTrue((project / "quickly.json").is_file())
        self.assertNotIn("license", json.loads((project / "quickly.json").read_text()))
        self.assertIn(str(project), self.output.getvalue())

    def test_navigation_run_and_copy(self):
        destination = self.root / "copies"
        destination.mkdir()
        actions = ["", "b", "", "", "r", "c", str(destination), "q"]
        with mock.patch("builtins.input", side_effect=actions), \
             mock.patch("quickly.commands.tutorial.subprocess.call", return_value=0) as run, \
             contextlib.redirect_stdout(self.output):
            code = main(["tutorial", "--dir", str(self.root), "--name", "demo", "--license", "MIT"])
        self.assertEqual(code, 0)
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs["cwd"], self.root / "demo")
        self.assertIn("src/demo/window.py", self.output.getvalue())
        self.assertTrue((destination / "demo" / "LICENSE").is_file())
        self.assertEqual(json.loads((self.root / "demo" / "quickly.json").read_text())["license"], "MIT")

    def test_run_step_finds_the_generated_package(self):
        real_call = subprocess.call

        def find_package(command, **options):
            # Locate the package as "python -m" would, without importing GTK.
            code = "import importlib.util, sys; sys.exit(importlib.util.find_spec(sys.argv[1]) is None)"
            return real_call([command[0], "-c", code, command[2]], **options)

        with mock.patch("builtins.input", side_effect=["", "", "r", "q"]), \
             mock.patch("quickly.commands.tutorial.subprocess.call", side_effect=find_package) as run, \
             contextlib.redirect_stdout(self.output):
            code = main(["tutorial", "--dir", str(self.root), "--name", "demo", "--license", "none"])
        self.assertEqual(code, 0)
        run.assert_called_once()
        self.assertNotIn("Application exited with status", self.output.getvalue())

    def test_copy_refuses_existing_or_nested_destination(self):
        project = self.root / "demo"
        project.mkdir()
        with self.assertRaises(QuicklyError):
            copy_project(project, self.root)
        with self.assertRaises(QuicklyError):
            copy_project(project, project)

    def test_eof_before_creation(self):
        with mock.patch("builtins.input", side_effect=EOFError), contextlib.redirect_stdout(self.output):
            self.assertEqual(main(["tutorial"]), 0)
        self.assertIn("Tutorial ended", self.output.getvalue())
