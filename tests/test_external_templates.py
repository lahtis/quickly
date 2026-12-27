# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.templates import discover_templates, template_defaults

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/custom-templates"


class ExternalTemplatesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": str(EXAMPLE)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_create_and_add_from_example(self):
        root = create_project("console-example", "my-app", self.temp.name, use_git=False,
                              license_identifier="MIT")
        metadata = load_project(root)
        self.assertEqual(metadata["template_version"], 1)
        self.assertEqual(metadata["license"], "MIT")
        self.assertNotIn("GPL-3.0-or-later", (root / "my_app/__main__.py").read_text())
        previous = Path.cwd()
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                status = main(["add", "module", "helpers", "--json"])
        finally:
            os.chdir(previous)
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "ok")
        self.assertIn("Helpers", (root / "my_app/helpers.py").read_text())
        self.assertIn("SPDX-License-Identifier: MIT", (root / "my_app/helpers.py").read_text())

    def test_duplicate_names_are_rejected(self):
        duplicate = Path(self.temp.name) / "templates/ubuntu-application"
        duplicate.mkdir(parents=True)
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": self.temp.name}):
            with self.assertRaisesRegex(QuicklyError, "duplicate template"):
                discover_templates()

    def test_invalid_metadata_is_rejected_before_creation(self):
        root = Path(self.temp.name)
        template = root / "templates/broken"
        template.mkdir(parents=True)
        (template / "quickly.json").write_text('{"template": "broken"}', encoding="utf-8")
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": str(root)}):
            with self.assertRaisesRegex(QuicklyError, "name and pkg"):
                create_project("broken", "my-app", root, use_git=False)
        self.assertFalse((root / "my-app").exists())

    def test_newer_external_revision_is_rejected(self):
        root = create_project("console-example", "my-app", self.temp.name, use_git=False)
        metadata = load_project(root)
        metadata["template_version"] += 1
        (root / "quickly.json").write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(QuicklyError, "newer template revision"):
            load_project(root)

    def test_snippets_do_not_overwrite_existing_files(self):
        root = create_project("console-example", "my-app", self.temp.name, use_git=False)
        previous = Path.cwd()
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["add", "module", "helpers", "--json"]), 0)
                self.assertEqual(main(["add", "module", "helpers", "--json"]), 1)
        finally:
            os.chdir(previous)

    def test_relative_paths_are_rejected(self):
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": "relative"}):
            with self.assertRaisesRegex(QuicklyError, "absolute directories"):
                discover_templates()

    def test_missing_absolute_path_is_rejected(self):
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": "/no/such/quickly/templates"}):
            with self.assertRaisesRegex(QuicklyError, "absolute directories"):
                discover_templates()

    def test_template_symlink_is_rejected(self):
        root = Path(self.temp.name) / "symlink-template"
        shutil.copytree(EXAMPLE, root)
        target = root / "templates" / "console-example" / "escape.txt"
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        target.symlink_to(outside)
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": str(root)}):
            with self.assertRaisesRegex(QuicklyError, "symlink"):
                create_project("console-example", "my-app", self.temp.name, use_git=False)

    def test_template_symlinked_directory_escape_is_rejected(self):
        root = Path(self.temp.name) / "symlink-dir-template"
        shutil.copytree(EXAMPLE, root)
        outside_dir = Path(self.temp.name) / "outside"
        outside_dir.mkdir()
        (outside_dir / "secret.txt").write_text("secret", encoding="utf-8")
        link = root / "templates" / "console-example" / "linked"
        link.symlink_to(outside_dir, target_is_directory=True)
        with patch.dict(os.environ, {"QUICKLY_TEMPLATE_PATH": str(root)}):
            with self.assertRaisesRegex(QuicklyError, "template"):
                create_project("console-example", "my-app", self.temp.name, use_git=False)

    def test_user_config_directory_is_discovered_without_environment_path(self):
        home = Path(self.temp.name)
        config = home / ".config/quickly"
        shutil.copytree(EXAMPLE, config)
        with patch.dict(os.environ, {"HOME": str(home), "XDG_CONFIG_HOME": "",
                                     "QUICKLY_TEMPLATE_PATH": ""}):
            root = create_project("console-example", "my-app", home, use_git=False)
            self.assertEqual(load_project(root)["template"], "console-example")
            self.assertIn("console-example", discover_templates())

    def test_xdg_config_home_and_duplicate_root(self):
        config_home = Path(self.temp.name) / "config"
        config = config_home / "quickly"
        shutil.copytree(EXAMPLE, config)
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(config_home),
                                     "QUICKLY_TEMPLATE_PATH": str(config)}):
            self.assertIn("console-example", discover_templates())


class TemplateDefaultsTest(unittest.TestCase):
    def test_general_values_and_validation(self):
        variables = {"title": "My App"}
        self.assertEqual(template_defaults({}, variables)["description"], "My App is a Python application.")
        given = template_defaults({"_quickly_defaults": {"summary": "$title tool"}}, variables)
        self.assertEqual((given["summary"], given["next_steps"]), ("My App tool", {"quickly run": "start the app"}))
        for bad in ([], {"summary": 1}, {"description": ""}, {"next_steps": []}, {"next_steps": {"quickly run": 1}},
                    {"interface": "no"}):
            with self.subTest(bad), self.assertRaisesRegex(QuicklyError, "_quickly_defaults"):
                template_defaults({"_quickly_defaults": bad}, variables)
