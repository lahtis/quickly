# SPDX-License-Identifier: GPL-3.0-or-later
"""Check projects created from the ubuntu-cli template."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands import design
from quickly.commands.license import set_project_license
from quickly.commands.new import create_project
from quickly.commands.package import build_deb, package_config
from quickly.commands.share import PpaConfig, write_debian_files
from quickly.project import load_project

MAINTAINER = "Test <t@example.com>"


class CliTemplateTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.root = create_project("ubuntu-cli", "my-tool", self.tmp, use_git=False)

    def quickly(self, *arguments, stdin=""):
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        return subprocess.run([sys.executable, "-m", "quickly", *arguments], cwd=self.root, env=env,
                              input=stdin, capture_output=True, text=True, check=False)

    def test_files_are_complete_and_need_no_gtk(self):
        files = {path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(files, {
            ".gitignore", "CHANGELOG.md", "README.md", "pyproject.toml", "quickly.json", "tests/test_cli.py",
            *(f"src/my_tool/{name}.py" for name in ("__init__", "__main__", "cli", "core")),
        })
        for name in files:
            text = (self.root / name).read_text(encoding="utf-8")
            for unexpected in ("$", "{{", "GTK", "gi.repository", "SPDX", "Quickly template source", "_quickly_"):
                self.assertNotIn(unexpected, text, name)
        self.assertEqual(load_project(self.root)["description"], "My Tool is a command-line program.")

    def test_generated_tests_pass(self):
        # Awkward metadata must not break the generated code.
        root = create_project("ubuntu-cli", "odd-tool", self.tmp, use_git=False,
                              description="Counts \"100%\" & 'more'", license_identifier="MIT")
        for project in (self.root, root):
            result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=project,
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ran 4 tests", result.stderr)
        set_project_license(root, "ISC")
        self.assertIn("SPDX-License-Identifier: ISC", (root / "tests/test_cli.py").read_text())
        help_text = subprocess.run([sys.executable, "-m", "odd_tool", "--help"], cwd=root / "src",
                                   capture_output=True, text=True, check=False)
        self.assertIn("Counts \"100%\" & 'more'", help_text.stdout)

    def test_quickly_run_passes_arguments_input_and_exit_code(self):
        result = self.quickly("run", "--", "count", "--json", "-", stdin="a b\n")
        self.assertEqual((result.returncode, json.loads(result.stdout)[0]["words"]), (0, 2))
        self.assertEqual(self.quickly("run", "--", "count", "missing").returncode, 1)
        self.assertEqual(self.quickly("run").returncode, 2)

    def test_closed_pipe_is_not_an_error_message(self):
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as output:
            result = subprocess.run([sys.executable, "-m", "my_tool", "count", __file__], cwd=self.root / "src",
                                    stdout=output, stderr=subprocess.PIPE, text=True, check=False)
        self.assertEqual((result.returncode, result.stderr), (1, ""))

    def test_new_shows_commands_that_work(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["new", "ubuntu-cli", "other-tool", "--dir", str(self.tmp), "--no-git", "--json"]), 0)
        steps = json.loads(output.getvalue())["next_steps"]
        self.assertEqual(steps[1:], ["quickly run -- --help", "quickly run -- count README.md"])
        for step in steps[1:]:
            result = self.quickly(*step.split()[1:])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_added_command_works(self):
        self.assertIn("Updated src/my_tool/cli.py", self.quickly("add", "command", "say-hello").stdout)
        self.assertEqual(self.quickly("add", "command", "wave").returncode, 0)
        for name in ("say-hello", "wave"):
            result = self.quickly("run", "--", name, "Quickly", "--upper")
            self.assertEqual((result.returncode, result.stdout), (0, "HELLO, QUICKLY!\n"), result.stderr)
        # A second command with the name of the example would stop the program from starting.
        result = json.loads(self.quickly("add", "command", "count", "--json").stdout)["data"]
        self.assertFalse(result["wired"])
        self.assertIn('already contains add_parser("count"', result["wiring_problem"])
        self.assertEqual(self.quickly("run", "--", "count", "README.md").returncode, 0)

    def test_added_command_works_when_wired_as_instructed(self):
        steps = json.loads(self.quickly("add", "command", "say-hello", "--no-wire", "--json").stdout)["next_steps"]
        cli = self.root / "src/my_tool/cli.py"
        text = cli.read_text(encoding="utf-8")
        text = text.replace("from . import __version__\n", f"from . import __version__\n{steps[0]}\n")
        cli.write_text(text.replace("    return parser\n", f"    {steps[1]}\n    return parser\n"), encoding="utf-8")
        result = self.quickly("run", "--", "say-hello", "Quickly", "--upper")
        self.assertEqual((result.returncode, result.stdout), (0, "HELLO, QUICKLY!\n"), result.stderr)
        self.assertEqual(self.quickly("run", "--", "count", "README.md").returncode, 0)
        self.assertEqual(self.quickly("add", "command", "say-hello").returncode, 1)
        self.assertIn("quickly run -- <name> --help", self.quickly("add", "command", "--help").stdout)

    def test_design_explains_that_there_is_no_interface(self):
        with mock.patch.object(design, "find_project_root", return_value=self.root), \
             mock.patch.object(design, "find_cambalache", return_value=["cambalache"]), \
             mock.patch.object(design.subprocess, "Popen") as start, \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(["design"]), 1)
            self.assertIn("no user interface to design", errors.getvalue())
            start.assert_not_called()
            # The command works again when the user adds an interface.
            (self.root / "window.ui").write_text("<interface/>", encoding="utf-8")
            start.return_value.poll.return_value = None
            start.return_value.pid = 1
            self.assertEqual(main(["design"]), 0)
            start.assert_called_once()

    def test_added_module_works(self):
        self.assertEqual(self.quickly("add", "module", "task-list").returncode, 0)
        code = "from my_tool.task_list import TaskList; t = TaskList(); t.add(' a '); print(t.items)"
        result = subprocess.run([sys.executable, "-c", code], cwd=self.root / "src",
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.stdout, "['a']\n", result.stderr)

    @unittest.skipUnless(shutil.which("dpkg-deb"), "dpkg-deb is not installed")
    def test_debian_package_contains_a_working_program(self):
        deb = build_deb(self.root, load_project(self.root), MAINTAINER)
        depends = subprocess.run(["dpkg-deb", "-f", str(deb), "Depends"], capture_output=True, text=True, check=True)
        self.assertEqual(depends.stdout.strip(), "python3 (>= 3.10)")
        installed = self.tmp / "installed"
        subprocess.run(["dpkg-deb", "-x", str(deb), str(installed)], check=True)
        self.assertFalse((installed / "usr/share/applications").exists())
        env = dict(os.environ, PYTHONPATH=str(installed / "usr/lib/python3/dist-packages"))
        result = subprocess.run([sys.executable, str(installed / "usr/bin/my-tool"), "count"], env=env,
                                input="a b\n", capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout), (0, "-: lines 1, words 2, characters 4\n"), result.stderr)

    def test_ppa_source_starts_the_program(self):
        config = package_config(self.root, load_project(self.root), MAINTAINER)
        write_debian_files(self.root, PpaConfig("ppa:me/test", "noble", "0.1.0-0ppa1", "0.1.0", None, config))
        self.assertIn("from my_tool.cli import main", (self.root / "debian/launcher").read_text())
        self.assertNotIn("applications", (self.root / "debian/rules").read_text())


if __name__ == "__main__":
    unittest.main()
