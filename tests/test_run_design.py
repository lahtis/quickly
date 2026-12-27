# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import signal
import subprocess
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
        sub = self.root / "src" / "my_app" / "ui"
        self.assertEqual(find_project_root(sub), self.root)

    def test_find_root_fails_outside_project(self):
        with self.assertRaises(QuicklyError):
            find_project_root(self.tmp)

    def test_load_project(self):
        project = load_project(self.root)
        self.assertEqual(project["pkg"], "my_app")
        self.assertEqual(project["template"], "ubuntu-application")

    def test_load_project_rejects_missing_or_empty_package(self):
        path = self.root / "quickly.json"
        project = json.loads(path.read_text())
        for value in (None, "", 42):
            project["pkg"] = value
            path.write_text(json.dumps(project))
            with self.assertRaises(QuicklyError):
                load_project(self.root)

    def test_run_command(self):
        project = load_project(self.root)
        self.assertEqual(build_command(project, ["--x"]), [sys.executable, "-m", "my_app", "--x"])

    def test_run_calls_app_from_project_root(self):
        cwd = os.getcwd()
        os.chdir(self.root / "src" / "my_app")
        try:
            with mock.patch("subprocess.Popen") as call:
                call.return_value.wait.return_value = 3
                code = main(["run", "--", "--flag", "--", "file"])
        finally:
            os.chdir(cwd)
        self.assertEqual(code, 3)
        args, kwargs = call.call_args
        self.assertEqual(args[0], [sys.executable, "-m", "my_app", "--flag", "--", "file"])
        self.assertEqual(kwargs["cwd"], self.root)

    def test_run_forwards_interrupt_and_returns_130(self):
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            with mock.patch("subprocess.Popen") as popen:
                process = popen.return_value
                process.wait.side_effect = [KeyboardInterrupt(), 0]
                process.poll.return_value = None
                self.assertEqual(main(["run"]), 130)
                process.send_signal.assert_called_once_with(signal.SIGINT)
        finally:
            os.chdir(cwd)

    def test_run_stops_application_if_interrupt_is_ignored(self):
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            with mock.patch("subprocess.Popen") as popen:
                process = popen.return_value
                process.wait.side_effect = [
                    KeyboardInterrupt(), subprocess.TimeoutExpired("app", 2),
                    subprocess.TimeoutExpired("app", 2), 0,
                ]
                process.poll.return_value = None
                self.assertEqual(main(["run"]), 130)
                process.terminate.assert_called_once()
                process.kill.assert_called_once()
        finally:
            os.chdir(cwd)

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

    def test_design_finds_ui_in_another_layout(self):
        project = load_project(self.root)
        expected = self.root / "src" / "my_app" / "ui" / "main.ui"
        self.assertEqual(design.find_main_ui(self.root, project), expected)
        expected.unlink()
        alternate = self.root / "src/ui/main.ui"
        alternate.parent.mkdir(parents=True)
        alternate.write_text("<interface/>")
        self.assertEqual(design.find_main_ui(self.root, project), alternate)
        alternate.unlink()
        self.assertIsNone(design.find_main_ui(self.root, project))

    def test_design_reports_launch_failure(self):
        with mock.patch.object(design, "find_project_root", return_value=self.root), \
             mock.patch.object(design, "find_cambalache", return_value=["cambalache"]), \
             mock.patch.object(design.subprocess, "Popen", side_effect=OSError("failed")):
            with self.assertRaises(QuicklyError):
                design.run(None)

    def test_design_reports_immediate_exit(self):
        process = mock.Mock()
        process.poll.return_value = 2
        with mock.patch.object(design, "find_project_root", return_value=self.root), \
             mock.patch.object(design, "find_cambalache", return_value=["cambalache"]), \
             mock.patch.object(design.subprocess, "Popen", return_value=process):
            with self.assertRaisesRegex(QuicklyError, "status 2"):
                design.run(None)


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
