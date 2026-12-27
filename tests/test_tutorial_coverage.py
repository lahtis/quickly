# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from quickly.commands.tutorial import ask_license, ask_name, copy_project, run
from quickly.errors import QuicklyError


class TutorialCoverageTest(unittest.TestCase):
    def test_ask_name_retries_on_invalid(self):
        with mock.patch("builtins.input", side_effect=["Bad Name", "good-name"]):
            with mock.patch("builtins.print"):
                self.assertEqual(ask_name(), "good-name")

    def test_ask_license_retries_and_accepts_none(self):
        with mock.patch("builtins.input", side_effect=["BAD", "none"]):
            with mock.patch("builtins.print"):
                self.assertIsNone(ask_license())

    def test_ask_license_accepts_spdx(self):
        with mock.patch("builtins.input", side_effect=["MIT"]):
            with mock.patch("builtins.print"):
                self.assertEqual(ask_license(), "MIT")

    def test_copy_project_missing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "proj"
            project.mkdir()
            with self.assertRaisesRegex(QuicklyError, "destination directory does not exist"):
                copy_project(project, Path(tmp) / "missing")

    def test_copy_project_oserror(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "proj"
            project.mkdir()
            dest = Path(tmp) / "dest"
            dest.mkdir()
            with mock.patch("quickly.commands.tutorial.shutil.copytree", side_effect=OSError("boom")):
                with self.assertRaisesRegex(QuicklyError, "could not copy the project"):
                    copy_project(project, dest)

    def test_run_json_rejected(self):
        args = SimpleNamespace(json=True)
        with self.assertRaisesRegex(QuicklyError, "does not support --json"):
            run(args)

    def test_run_interactive_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "copydest"
            dest.mkdir()
            args = SimpleNamespace(json=False, dir=Path(tmp), name=None, license=None)
            # name prompt, license prompt, then: enter, enter (to step 2), r, enter, b, enter, enter, c, bad copy, c, good copy, q
            inputs = iter([
                "my-tut",          # ask_name
                "none",            # ask_license
                "",                # step 0 continue
                "",                # step 1 continue -> step 2
                "r",               # run
                "",                # step 2 continue -> step 3
                "b",               # back to step 2
                "",                # continue -> step 3
                "c",               # copy
                str(dest / "nope" / "x"),  # bad copy destination
                "c",               # copy again
                str(dest),         # good destination
                "q",               # quit
            ])
            with mock.patch("builtins.input", side_effect=lambda prompt="": next(inputs)):
                with mock.patch("quickly.commands.tutorial.subprocess.call", return_value=2) as call:
                    with mock.patch("builtins.print"):
                        result = run(args)
            self.assertEqual(result, 0)
            call.assert_called_once()
            self.assertTrue((dest / "my-tut").exists())

    def test_run_eof_ends_tutorial(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = SimpleNamespace(json=False, dir=Path(tmp), name="my-tut2", license="none")
            with mock.patch("builtins.input", side_effect=EOFError):
                with mock.patch("builtins.print"):
                    result = run(args)
        self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
