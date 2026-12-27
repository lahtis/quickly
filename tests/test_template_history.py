# SPDX-License-Identifier: GPL-3.0-or-later
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly import template_history
from quickly.errors import QuicklyError


class TemplateHistoryTest(unittest.TestCase):
    def test_every_template_change_has_a_recorded_revision(self):
        for name in template_history.bundled_templates():
            with self.subTest(name):
                self.assertIsNone(template_history.unrecorded_change(name))

    def test_history_is_complete(self):
        versions = template_history.load_versions("ubuntu-application")
        revisions = [revision for revision, _ in versions]
        self.assertEqual(revisions, sorted(revisions))
        self.assertGreater(revisions.count(4), 1)
        for revision, files in versions:
            with self.subTest(revision):
                self.assertIn("src/{{pkg}}/window.py", files)
                self.assertNotIn("quickly.json", files)

    def test_changed_template_needs_a_new_revision(self):
        now = json.loads((template_history.TEMPLATES / "ubuntu-cli/quickly.json").read_text())["template_version"]
        with tempfile.TemporaryDirectory() as tmp:
            templates = Path(tmp) / "templates"
            shutil.copytree(template_history.TEMPLATES, templates)
            metadata = templates / "ubuntu-cli/quickly.json"
            with mock.patch.object(template_history, "TEMPLATES", templates), \
                 mock.patch.object(template_history, "resolve_template") as resolve:
                resolve.return_value = (None, {"template_version": now})
                self.assertFalse(template_history.record("ubuntu-cli"))
                metadata.write_text(metadata.read_text() + "\n")  # Metadata is not part of the content.
                self.assertFalse(template_history.record("ubuntu-cli"))
                (templates / "ubuntu-cli/README.md").write_text("changed")
                self.assertIn("Increase template_version", template_history.unrecorded_change("ubuntu-cli"))
                with self.assertRaisesRegex(QuicklyError, "Increase template_version"):
                    template_history.record("ubuntu-cli")
                resolve.return_value = (None, {"template_version": now + 1})
                self.assertIn("not recorded", template_history.unrecorded_change("ubuntu-cli"))
                self.assertTrue(template_history.record("ubuntu-cli"))
                self.assertIsNone(template_history.unrecorded_change("ubuntu-cli"))
                self.assertEqual([number for number, _ in template_history.load_versions("ubuntu-cli")],
                                 list(range(1, now + 2)))
                resolve.return_value = (None, {"template_version": now})
                self.assertIn("older than", template_history.unrecorded_change("ubuntu-cli"))
                self.assertEqual(template_history.load_versions("missing"), [])
                template_history.history_path("ubuntu-cli").write_text("{}")
                with self.assertRaisesRegex(QuicklyError, "cannot read template history"):
                    template_history.load_versions("ubuntu-cli")


if __name__ == "__main__":
    unittest.main()
