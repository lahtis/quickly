# SPDX-License-Identifier: GPL-3.0-or-later
import json
import subprocess
import sys
import tempfile
import unittest
from quickly.commands.new import create_project


class GeneratedI18nContractTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", self.temp.name, use_git=False)
        self.pkg = self.root / "src" / "my_app"

    def test_project_metadata_schema_contract(self):
        data = json.loads((self.root / "quickly.json").read_text(encoding="utf-8"))
        self.assertEqual(
            set(data),
            {"template", "template_version", "name", "pkg", "schema_version", "generator_version",
             "app_id", "author", "website", "description"},
        )
        self.assertEqual(data["template"], "ubuntu-application")
        self.assertEqual(data["name"], "my-app")
        self.assertEqual(data["pkg"], "my_app")
        self.assertEqual(data["author"], "")
        self.assertEqual(data["website"], "")
        self.assertEqual(data["description"], "My App is a GTK 4 application.")
        self.assertIsInstance(data["schema_version"], int)
        self.assertIsInstance(data["template_version"], int)

    def test_generated_i18n_uses_package_domain(self):
        i18n = (self.pkg / "i18n.py").read_text(encoding="utf-8")
        self.assertIn('DOMAIN = "my_app"', i18n)
        self.assertIn("bindtextdomain(DOMAIN", i18n)
        self.assertIn("textdomain(DOMAIN)", i18n)
        self.assertIn("return gettext.gettext", i18n)

    def test_setup_binds_the_domain_for_gtkbuilder(self):
        locale_dir = self.root / "po" / "locale"
        locale_dir.mkdir()
        # GtkBuilder reads the C library binding, so query that one directly.
        code = ("import locale, runpy, sys; module = runpy.run_path(sys.argv[1]); module['setup'](); "
                "print(locale.bindtextdomain(module['DOMAIN'], None))")
        result = subprocess.run([sys.executable, "-c", code, str(self.pkg / "i18n.py")],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), str(locale_dir.resolve()))

    def test_generated_ui_uses_translatable_strings_without_interface_domain(self):
        for name in ("main.ui", "about.ui"):
            ui = (self.pkg / "ui" / name).read_text(encoding="utf-8")
            self.assertIn('translatable="yes"', ui)
            self.assertNotIn("<interface domain=", ui)

    def test_builder_translation_domain_is_set_in_code(self):
        window = (self.pkg / "window.py").read_text(encoding="utf-8")
        about = (self.pkg / "about.py").read_text(encoding="utf-8")
        self.assertIn("builder.set_translation_domain(DOMAIN)", window)
        self.assertIn("builder.set_translation_domain(DOMAIN)", about)
        self.assertIn("from .i18n import DOMAIN", window)
        self.assertIn("from .i18n import DOMAIN", about)

    def test_localization_scaffold_files_exist(self):
        self.assertTrue((self.root / "po" / "LINGUAS").is_file())
        self.assertTrue((self.root / "po" / "POTFILES.in").is_file())
        potfiles = (self.root / "po" / "POTFILES.in").read_text(encoding="utf-8")
        self.assertIn("src/my_app/app.py", potfiles)
        self.assertIn("src/my_app/ui/main.ui", potfiles)
