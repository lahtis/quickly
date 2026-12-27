# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from quickly._versio import __version__
from quickly.cli import main
from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import PROJECT_SCHEMA_VERSION, load_project, template_revision


class ProjectVersionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", self.temp.name, use_git=False)
        self.metadata = self.root / "quickly.json"

    def write_metadata(self, data):
        self.metadata.write_text(json.dumps(data), encoding="utf-8")

    def test_new_project_records_independent_versions(self):
        data = load_project(self.root)
        self.assertEqual(data["schema_version"], PROJECT_SCHEMA_VERSION)
        self.assertEqual(data["generator_version"], __version__)
        self.assertEqual(data["template_version"], template_revision(data["template"]))
        self.assertNotIn("developer", data)

    def test_invalid_utf8_metadata_is_reported(self):
        self.metadata.write_bytes(b'{"name": "\xff"}')
        previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["add", "--list", "--json"]), 1)
        self.assertIn("cannot read", json.loads(output.getvalue())["message"])

    def test_package_name_cannot_be_a_path(self):
        for pkg in ("../../outside", "/tmp/outside", "..", "a/b"):
            self.write_metadata({"name": "my-app", "pkg": pkg})
            with self.subTest(pkg), self.assertRaisesRegex(QuicklyError, "'pkg' must be a Python package name"):
                load_project(self.root)

    def test_legacy_project_remains_unchanged(self):
        fixture = Path(__file__).parent / "fixtures/legacy-project/quickly.json"
        self.metadata.write_bytes(fixture.read_bytes())
        before = self.metadata.read_bytes()
        data = load_project(self.root)
        self.assertEqual(data["name"], "legacy-app")
        self.assertNotIn("schema_version", data)
        self.assertEqual(self.metadata.read_bytes(), before)

    def test_legacy_project_can_add_a_feature_without_migration(self):
        fixture = Path(__file__).parent / "fixtures/legacy-project/quickly.json"
        self.metadata.write_bytes(fixture.read_bytes())
        (self.root / "src" / "my_app").rename(self.root / "legacy_app")
        (self.root / "src").rmdir()
        previous = Path.cwd()
        os.chdir(self.root)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                status = main(["add", "window", "settings", "--json"])
        finally:
            os.chdir(previous)
        self.assertEqual(status, 0)
        self.assertTrue((self.root / "legacy_app/settings_window.py").is_file())
        self.assertEqual(self.metadata.read_bytes(), fixture.read_bytes())

    def test_source_root_resolves_src_and_legacy_layouts(self):
        from quickly.project import source_root, package_dir
        # default src-layout project
        self.assertEqual(source_root(self.root, self.project_data()), self.root / "src")
        self.assertEqual(package_dir(self.root, self.project_data()), self.root / "src" / "my_app")
        # legacy flat layout
        (self.root / "src" / "my_app").rename(self.root / "legacy_app")
        (self.root / "src").rmdir()
        legacy = {"pkg": "legacy_app"}
        self.assertEqual(source_root(self.root, legacy), self.root)
        self.assertEqual(package_dir(self.root, legacy), self.root / "legacy_app")

    def project_data(self):
        return json.loads((self.metadata).read_text(encoding="utf-8"))

    def test_legacy_flat_layout_license_json_does_not_migrate_metadata(self):
        fixture = Path(__file__).parent / "fixtures/legacy-project/quickly.json"
        self.metadata.write_bytes(fixture.read_bytes())
        (self.root / "src" / "my_app").rename(self.root / "legacy_app")
        (self.root / "src").rmdir()
        previous = Path.cwd()
        os.chdir(self.root)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                status = main(["license", "GPL-3.0-or-later", "--json"])
        finally:
            os.chdir(previous)
        self.assertEqual(status, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["license"], "GPL-3.0-or-later")
        data = json.loads(self.metadata.read_text(encoding="utf-8"))
        self.assertEqual(data["license"], "GPL-3.0-or-later")
        self.assertNotIn("schema_version", data)
        self.assertNotIn("template_version", data)
        self.assertNotIn("generator_version", data)

    def test_newer_schema_is_rejected_with_json_error(self):
        data = load_project(self.root)
        data["schema_version"] = PROJECT_SCHEMA_VERSION + 1
        self.write_metadata(data)
        previous = Path.cwd()
        os.chdir(self.root)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                status = main(["add", "about", "--json"])
        finally:
            os.chdir(previous)
        self.assertEqual(status, 1)
        self.assertIn("newer project schema", json.loads(output.getvalue())["message"])
        self.assertFalse((self.root / "src" / "my_app" / "settings_window.py").exists())

    def test_newer_template_and_invalid_versions_are_rejected(self):
        data = load_project(self.root)
        data["template_version"] += 1
        self.write_metadata(data)
        with self.assertRaisesRegex(QuicklyError, "newer template revision"):
            load_project(self.root)
        for field, value in (("schema_version", True), ("template_version", 0),
                             ("generator_version", "")):
            with self.subTest(field=field):
                data = dict(data, template_version=template_revision(data["template"]))
                data.pop("schema_version", None)
                data["schema_version"] = PROJECT_SCHEMA_VERSION
                data["generator_version"] = __version__
                data[field] = value
                self.write_metadata(data)
                with self.assertRaisesRegex(QuicklyError, field):
                    load_project(self.root)
