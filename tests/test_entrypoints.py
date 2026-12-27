# SPDX-License-Identifier: GPL-3.0-or-later
import importlib
import runpy
import sys
import unittest
from unittest import mock


class EntrypointsTest(unittest.TestCase):
    def test_init_fallback_when_version_missing(self):
        import quickly
        original = sys.modules.get("quickly._versio")
        try:
            sys.modules["quickly._versio"] = None  # force ImportError
            importlib.reload(quickly)
            self.assertEqual(quickly.__version__, "0.1.0")
            self.assertEqual(quickly.__developer__, "")
        finally:
            if original is None:
                sys.modules.pop("quickly._versio", None)
            else:
                sys.modules["quickly._versio"] = original
            importlib.reload(quickly)

    def test_main_module_calls_cli_main(self):
        with mock.patch("quickly.cli.main", return_value=0):
            with self.assertRaises(SystemExit) as err:
                runpy.run_module("quickly.__main__", run_name="__main__", alter_sys=True)
        self.assertEqual(err.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
