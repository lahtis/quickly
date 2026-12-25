# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import shutil
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from quickly.commands.new import create_project


def load_i18n(project_root):
    path = project_root / "src" / "my_app" / "i18n.py"
    spec = importlib.util.spec_from_file_location("my_app_i18n_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_catalog(base, lang, domain, message):
    directory = base / lang / "LC_MESSAGES"
    directory.mkdir(parents=True, exist_ok=True)
    po = directory / f"{domain}.po"
    po.write_text(
        'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n'
        f'"Language: {lang}\\n"\n\nmsgid "Button clicked!"\nmsgstr "{message}"\n',
        encoding="utf-8",
    )
    subprocess.run(
        ["msgfmt", str(po), "-o", str(directory / f"{domain}.mo")],
        check=True, capture_output=True, text=True,
    )


@unittest.skipUnless(shutil.which("msgfmt"), "msgfmt required")
class I18nTemplateTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", self.temp.name, use_git=False)
        self.i18n = load_i18n(self.root)
        self.domain = self.i18n.DOMAIN
        self.env_backup = {k: os.environ.get(k) for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}

    def tearDown(self):
        for key, value in self.env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def set_lang(self, language="", lang=""):
        os.environ.pop("LC_ALL", None)
        os.environ.pop("LC_MESSAGES", None)
        if language:
            os.environ["LANGUAGE"] = language
        else:
            os.environ.pop("LANGUAGE", None)
        if lang:
            os.environ["LANG"] = lang
        else:
            os.environ.pop("LANG", None)

    def test_active_languages_normalizes_locale(self):
        self.set_lang(language="fi:en", lang="fi_FI.UTF-8")
        self.assertEqual(self.i18n._active_languages()[:3], ["fi", "en", "fi_FI"])

    def test_selects_project_locale_when_language_present(self):
        project_locale = self.root / "po" / "locale"
        system_locale = Path(self.temp.name) / "system-locale"
        write_catalog(project_locale, "fi", self.domain, "Painiketta klikattu!")
        write_catalog(system_locale, "fi", self.domain, "Järjestelmä")
        self.i18n._candidate_dirs = lambda: iter([project_locale, system_locale])
        self.set_lang(language="fi", lang="fi_FI.UTF-8")
        self.assertEqual(self.i18n._select_locale_dir(), project_locale)

    def test_falls_back_to_system_locale_when_project_missing_language(self):
        project_locale = self.root / "po" / "locale"
        system_locale = Path(self.temp.name) / "system-locale"
        write_catalog(project_locale, "fi", self.domain, "Painiketta klikattu!")
        write_catalog(system_locale, "sv", self.domain, "Knappen klickades!")
        self.i18n._candidate_dirs = lambda: iter([project_locale, system_locale])
        self.set_lang(language="sv", lang="sv_SE.UTF-8")
        self.assertEqual(self.i18n._select_locale_dir(), system_locale)

    def test_uses_system_locale_when_project_locale_missing(self):
        project_locale = self.root / "po" / "locale"
        system_locale = Path(self.temp.name) / "system-locale"
        write_catalog(system_locale, "fi", self.domain, "Painiketta klikattu!")
        self.i18n._candidate_dirs = lambda: iter([project_locale, system_locale])
        self.set_lang(language="fi", lang="fi_FI.UTF-8")
        self.assertEqual(self.i18n._select_locale_dir(), system_locale)

    def test_prefers_project_locale_when_no_language_match(self):
        project_locale = self.root / "po" / "locale"
        system_locale = Path(self.temp.name) / "system-locale"
        write_catalog(project_locale, "fi", self.domain, "Painiketta klikattu!")
        write_catalog(system_locale, "sv", self.domain, "Knappen klickades!")
        self.i18n._candidate_dirs = lambda: iter([project_locale, system_locale])
        self.set_lang(language="de", lang="de_DE.UTF-8")
        self.assertEqual(self.i18n._select_locale_dir(), project_locale)

    def test_language_and_lang_locale_select_same_catalog(self):
        project_locale = self.root / "po" / "locale"
        system_locale = Path(self.temp.name) / "system-locale"
        write_catalog(project_locale, "fi", self.domain, "Painiketta klikattu!")
        write_catalog(system_locale, "sv", self.domain, "Knappen klickades!")
        self.i18n._candidate_dirs = lambda: iter([project_locale, system_locale])
        self.set_lang(language="fi", lang="")
        self.assertEqual(self.i18n._select_locale_dir(), project_locale)
        self.set_lang(language="", lang="fi_FI.UTF-8")
        self.assertEqual(self.i18n._select_locale_dir(), project_locale)


if __name__ == "__main__":
    unittest.main()
