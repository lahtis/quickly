# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import os
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.edit import editor_command, source_files
from quickly.commands.new import create_project
from quickly.errors import QuicklyError


class EditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = create_project(
            "ubuntu-application", "my-app", self.temp.name, use_git=False
        ).resolve()

    def tearDown(self):
        self.temp.cleanup()

    def test_editor_arguments_and_source_discovery(self):
        ignored = self.root / ".venv"
        ignored.mkdir()
        (ignored / "ignored.py").touch()
        files = source_files(self.root)
        self.assertIn(self.root / "src" / "my_app" / "app.py", files)
        self.assertIn(self.root / "src" / "my_app" / "ui" / "main.ui", files)
        self.assertNotIn(ignored / "ignored.py", files)
        command = editor_command(f'{shlex.quote(sys.executable)} -X "dev"')
        self.assertEqual(command[1:], ["-X", "dev"])

    def test_cli_from_subdirectory(self):
        previous = Path.cwd()
        os.chdir(self.root / "src" / "my_app" / "ui")
        try:
            with patch.dict(os.environ, {"EDITOR": shlex.quote(sys.executable)}), patch(
                "quickly.commands.edit.subprocess.run"
            ) as launch:
                launch.return_value.returncode = 0
                self.assertEqual(main(["edit"]), 0)
                args, kwargs = launch.call_args
                self.assertIn(str(self.root / "src" / "my_app" / "app.py"), args[0])
                self.assertEqual(kwargs["cwd"], self.root)
        finally:
            os.chdir(previous)

    def test_invalid_editor(self):
        for value in (None, " ", '"unclosed', "quickly-nonexistent-editor"):
            with self.subTest(value=value), self.assertRaises(QuicklyError):
                editor_command(value)

    def test_cli_errors_and_editor_exit_code(self):
        previous = Path.cwd()
        os.chdir(self.root)
        try:
            with patch.dict(os.environ, {"EDITOR": ""}), contextlib.redirect_stderr(
                io.StringIO()
            ) as errors:
                self.assertEqual(main(["edit"]), 1)
            self.assertIn("EDITOR", errors.getvalue())
            with patch.dict(os.environ, {"EDITOR": shlex.quote(sys.executable)}), patch(
                "quickly.commands.edit.subprocess.run"
            ) as launch:
                launch.return_value.returncode = 7
                self.assertEqual(main(["edit"]), 7)
                launch.side_effect = OSError("launch failed")
                with contextlib.redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(main(["edit"]), 1)
                self.assertIn("cannot start EDITOR", errors.getvalue())
        finally:
            os.chdir(previous)
