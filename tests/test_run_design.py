# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands import design
from quickly.commands.new import create_project
from quickly.commands.run import build_command
from quickly.errors import QuicklyError
from quickly.project import find_project_root, load_project


class ProjectTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.root = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)

    def tearDown(self):
        self._tmp.cleanup()

    def test_find_root_from_subdirectory(self):
        sub = self.root / "my_app" / "ui"
        self.assertEqual(find_project_root(sub), self.root)

    def test_find_root_fails_outside_project(self):
        with self.assertRaises(QuicklyError):
            find_project_root(self.tmp)

    def test_load_project(self):
        project = load_project(self.root)
        self.assertEqual(project["pkg"], "my_app")
        self.assertEqual(project["template"], "ubuntu-application")

    def test_run_command(self):
        project = load_project(self.root)
        self.assertEqual(build_command(project, ["--x"]), [sys.executable, "-m", "my_app", "--x"])

    def test_run_calls_app_from_project_root(self):
        cwd = os.getcwd()
        os.chdir(self.root / "my_app")
        try:
            with mock.patch("subprocess.call", return_value=3) as call:
                code = main(["run", "--", "--flag"])
        finally:
            os.chdir(cwd)
        self.assertEqual(code, 3)
        args, kwargs = call.call_args
        self.assertEqual(args[0], [sys.executable, "-m", "my_app", "--flag"])
        self.assertEqual(kwargs["cwd"], self.root)

    def test_design_command_with_and_without_cmb(self):
        self.assertIsNone(design.find_cambalache_project(self.root))
        self.assertEqual(design.build_command(["cambalache"], None), ["cambalache"])
        (self.root / "my-app.cmb").write_text("<cambalache-project/>")
        cmb = design.find_cambalache_project(self.root)
        self.assertEqual(cmb.name, "my-app.cmb")
        self.assertEqual(design.build_command(["cambalache"], cmb), ["cambalache", str(cmb)])

    def test_design_finds_nested_cmb_and_prefers_root(self):
        ui = self.root / "ui"
        ui.mkdir()
        nested = ui / "project.cmb"
        nested.write_text("<cambalache-project/>")
        self.assertEqual(design.find_cambalache_project(self.root), nested)
        root_file = self.root / "project.cmb"
        root_file.write_text("<cambalache-project/>")
        self.assertEqual(design.find_cambalache_project(self.root), root_file)


class FindCambalacheTest(unittest.TestCase):
    def test_native_binary_first(self):
        with mock.patch("shutil.which", side_effect=lambda n: "/usr/bin/" + n):
            self.assertEqual(design.find_cambalache(), ["cambalache"])

    def test_flatpak_fallback(self):
        which = lambda n: "/usr/bin/flatpak" if n == "flatpak" else None
        with mock.patch("shutil.which", side_effect=which), mock.patch(
            "subprocess.run", return_value=mock.Mock(returncode=0)
        ):
            self.assertEqual(design.find_cambalache(), ["flatpak", "run", "ar.xjuan.Cambalache"])

    def test_not_installed(self):
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaises(QuicklyError):
                design.find_cambalache()


if __name__ == "__main__":
    unittest.main()
