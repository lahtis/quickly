# SPDX-License-Identifier: GPL-3.0-or-later
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from quickly.cli import main
from quickly.errors import QuicklyError
from quickly.results import CommandResult


class CliTest(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_version_json(self):
        code, out, _ = self.run_main(["--json", "--version"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["status"], "ok")
        self.assertIn("version", data["data"])

    def test_about_json(self):
        code, out, _ = self.run_main(["--json", "--about"])
        data = json.loads(out)
        self.assertIn("developer", data["data"])

    def test_version_plain(self):
        code, out, _ = self.run_main(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("quickly", out)

    def test_about_plain(self):
        code, out, _ = self.run_main(["--about"])
        self.assertEqual(code, 0)
        self.assertIn("Developer:", out)

    def test_no_command_json(self):
        code, out, _ = self.run_main(["--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertIn("usage", data["message"].lower())

    def test_no_command_plain(self):
        code, out, _ = self.run_main([])
        self.assertEqual(code, 0)
        self.assertIn("usage:", out.lower())

    def test_json_argparse_error(self):
        code, out, _ = self.run_main(["--json", "no-such-command"])
        self.assertNotEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["status"], "error")

    def test_json_command_returns_non_commandresult(self):
        fake = mock.Mock(return_value=None)
        with mock.patch("quickly.cli.build_parser") as build:
            parser = mock.Mock()
            args = mock.Mock()
            args.version = False
            args.about = False
            args.func = fake
            parser.parse_args.return_value = args
            build.return_value = parser
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--json", "anything"])
        data = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "ok")

    def test_json_keyboard_interrupt(self):
        fake = mock.Mock(side_effect=KeyboardInterrupt)
        with mock.patch("quickly.cli.build_parser") as build:
            parser = mock.Mock()
            args = mock.Mock(version=False, about=False, func=fake)
            parser.parse_args.return_value = args
            build.return_value = parser
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--json", "anything"])
        data = json.loads(out.getvalue())
        self.assertEqual(code, 130)
        self.assertEqual(data["message"], "Interrupted.")

    def test_plain_keyboard_interrupt(self):
        fake = mock.Mock(side_effect=KeyboardInterrupt)
        with mock.patch("quickly.cli.build_parser") as build:
            parser = mock.Mock()
            args = mock.Mock(version=False, about=False, func=fake)
            parser.parse_args.return_value = args
            build.return_value = parser
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["anything"])
        self.assertEqual(code, 130)
        self.assertIn("Interrupted.", err.getvalue())

    def test_json_quickly_error(self):
        fake = mock.Mock(side_effect=QuicklyError("boom"))
        with mock.patch("quickly.cli.build_parser") as build:
            parser = mock.Mock()
            args = mock.Mock(version=False, about=False, func=fake)
            parser.parse_args.return_value = args
            build.return_value = parser
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--json", "anything"])
        data = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(data["message"], "boom")

    def test_plain_quickly_error(self):
        fake = mock.Mock(side_effect=QuicklyError("boom"))
        with mock.patch("quickly.cli.build_parser") as build:
            parser = mock.Mock()
            args = mock.Mock(version=False, about=False, func=fake)
            parser.parse_args.return_value = args
            build.return_value = parser
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["anything"])
        self.assertEqual(code, 1)
        self.assertIn("boom", err.getvalue())


if __name__ == "__main__":
    unittest.main()
