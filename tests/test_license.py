# SPDX-License-Identifier: GPL-3.0-or-later
"""Check copyright details in generated license files."""

import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from quickly.cli import main
from quickly.commands.license import BUILTIN_LICENSE_NAMES, set_project_license
from quickly.commands.new import create_project
from quickly.commands.package import read_config


class LicenseCopyrightTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def create(self, **options):
        return create_project("ubuntu-application", "my-app", self.temp.name, use_git=False, **options)

    def run_cli(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(list(arguments)), 0)
        return output.getvalue()

    def test_year_and_author_are_filled(self):
        root = self.create(author="Matti Meikäläinen")
        for identifier in sorted(BUILTIN_LICENSE_NAMES):
            with self.subTest(identifier):
                set_project_license(root, identifier)
                text = (root / "LICENSE").read_text(encoding="utf-8")
                self.assertRegex(text, rf"Copyright \(c\) {datetime.now().year},? Matti Meikäläinen\n")
                self.assertNotIn("[", text)

    def test_bsd_3_clause_names_the_project_author_only(self):
        root = self.create(author="Matti", license_identifier="BSD-3-Clause")
        text = (root / "LICENSE").read_text(encoding="utf-8")
        self.assertNotIn("University", text)
        self.assertNotIn("Regents", text)
        self.assertIn("3. Neither the name of the copyright holder", text)

    def test_pyproject_uses_the_spdx_license_string(self):
        root = self.create()
        self.assertNotIn("license", read_config(root)["project"])
        pyproject = root / "pyproject.toml"
        # Projects from older Quickly versions have the deprecated table form.
        pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
            "[project]\n", '[project]\nlicense = {file = "LICENSE"}\n', 1), encoding="utf-8")
        for identifier in ("MIT", "ISC"):
            set_project_license(root, identifier)
            config = read_config(root)
            self.assertEqual(config["project"]["license"], identifier)
            self.assertEqual(config["build-system"]["requires"], ["setuptools>=77.0.3"])

    def test_missing_author_is_reported_and_can_be_fixed(self):
        arguments = ("new", "ubuntu-application", "my-app", "--dir", self.temp.name, "--no-git",
                     "--license", "MIT")
        self.assertIn("LICENSE has no copyright holder", self.run_cli(*arguments))
        root = Path(self.temp.name) / "my-app"
        self.assertIn("[fullname]", (root / "LICENSE").read_text(encoding="utf-8"))
        with mock.patch("quickly.commands.license.find_project_root", return_value=root):
            result = json.loads(self.run_cli("license", "MIT", "--json"))
            self.assertIn("LICENSE has no copyright holder", result["next_steps"][0])
            metadata = json.loads((root / "quickly.json").read_text(encoding="utf-8"))
            metadata["author"] = "Matti"
            (root / "quickly.json").write_text(json.dumps(metadata), encoding="utf-8")
            result = json.loads(self.run_cli("license", "MIT", "--json"))
        self.assertEqual(result["next_steps"], [])
        self.assertIn(" Matti\n", (root / "LICENSE").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
