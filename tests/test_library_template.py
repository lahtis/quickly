# SPDX-License-Identifier: GPL-3.0-or-later
"""Check projects created from the python-library template."""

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

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.commands.package import build_deb
from quickly.project import load_project

USE = "import my_lib; print(my_lib.make_slug('Hyvää päivää!'), my_lib.__version__)"


class LibraryTemplateTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.root = create_project("python-library", "my-lib", self.tmp, use_git=False)

    def quickly(self, *arguments):
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        return subprocess.run([sys.executable, "-m", "quickly", *arguments], cwd=self.root, env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)

    def run_tests(self, root):
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root,
                              capture_output=True, text=True, check=False)

    def test_files_are_complete(self):
        files = {path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(files, {
            ".gitignore", "CHANGELOG.md", "README.md", "pyproject.toml", "quickly.json", "tests/test_slug.py",
            "src/my_lib/__init__.py", "src/my_lib/slug.py", "src/my_lib/py.typed",
        })
        for name in files:
            text = (self.root / name).read_text(encoding="utf-8")
            for unexpected in ("$", "{{", "GTK", "SPDX", "Quickly template source", "_quickly_"):
                self.assertNotIn(unexpected, text, name)
        self.assertEqual(load_project(self.root)["description"], "My Lib is a Python library.")

    def test_generated_tests_pass(self):
        # Awkward metadata must not break the generated code.
        odd = create_project("python-library", "odd-lib", self.tmp, use_git=False, license_identifier="MIT",
                             description="Ends with a \\ and \"quotes\"")
        for root in (self.root, odd):
            result = self.run_tests(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ran 3 tests", result.stderr)

    def test_run_and_design_explain_what_to_do(self):
        result = self.quickly("run")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no program to start", result.stderr)
        self.assertIn("python3 -m unittest discover -s tests", result.stderr)
        self.assertIn("no user interface", self.quickly("design").stderr)
        # Adding a program makes the command work.
        (self.root / "src/my_lib/__main__.py").write_text("print('started')\n", encoding="utf-8")
        self.assertEqual(self.quickly("run").stdout, "started\n")

    def test_added_module_and_test_work_together(self):
        steps = json.loads(self.quickly("add", "module", "task-list", "--json").stdout)["next_steps"]
        self.assertIn("quickly add test task-list", steps[-1])
        self.assertEqual(self.quickly("add", "test", "task-list").returncode, 0)
        result = subprocess.run([sys.executable, "-c", "from my_lib import *; print(TaskList().add('a'), make_slug('B'))"],
                                cwd=self.root / "src", capture_output=True, text=True, check=False)
        self.assertEqual(result.stdout, "a b\n", result.stderr)
        result = self.run_tests(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 4 tests", result.stderr)
        # The new test notices real problems.
        module = self.root / "src/my_lib/task_list.py"
        module.write_text(module.read_text() + "\n\ndef undocumented():\n    return 1\n", encoding="utf-8")
        self.assertIn("documentation string is missing", self.run_tests(self.root).stderr)
        module.unlink()
        self.assertEqual(self.run_tests(self.root).returncode, 1)
        # A test needs its module, and the template already has a test for slug.
        self.assertIn("needs the file src/my_lib/missing.py", self.quickly("add", "test", "missing").stderr)
        self.assertEqual(self.quickly("add", "test", "slug").returncode, 1)

    def test_new_shows_the_test_command(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["new", "python-library", "other-lib", "--dir", str(self.tmp),
                                   "--no-git", "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue())["next_steps"][1:],
                         ["python3 -m unittest discover -s tests", "quickly edit"])

    @unittest.skipUnless(shutil.which("dpkg-deb"), "dpkg-deb is not installed")
    def test_debian_package_can_be_imported(self):
        deb = build_deb(self.root, load_project(self.root), "Test <t@example.com>")
        self.assertEqual(deb.name, "python3-my-lib_0.1.0_all.deb")
        installed = self.tmp / "installed"
        subprocess.run(["dpkg-deb", "-x", str(deb), str(installed)], check=True)
        modules = installed / "usr/lib/python3/dist-packages"
        self.assertTrue((modules / "my_lib/py.typed").is_file())
        self.assertFalse((installed / "usr/bin").exists())
        result = subprocess.run([sys.executable, "-c", USE], env=dict(os.environ, PYTHONPATH=str(modules)),
                                cwd=self.tmp, capture_output=True, text=True, check=False)
        self.assertEqual(result.stdout, "hyvaa-paivaa 0.1.0\n", result.stderr)


if __name__ == "__main__":
    unittest.main()
