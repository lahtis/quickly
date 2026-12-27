# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from quickly.commands.new import create_project
from quickly.commands.package import (
    build_control, build_deb, build_source_archive, copyright_text, deb_name, package_config, read_pyproject,
)
from quickly.commands.share import PpaConfig, write_debian_files
from quickly.errors import QuicklyError
from quickly.project import load_project


class ControlTest(unittest.TestCase):
    def test_deb_name_has_no_underscore(self):
        self.assertEqual(deb_name("my_app"), "my-app")

    def test_control_fields(self):
        text = build_control("my_app", "1.2.3", "My App", "A <a@b.c>",
                             depends=("python3-gi", "gir1.2-gtk-4.0"))
        self.assertIn("Package: my-app\n", text)
        self.assertIn("Version: 1.2.3\n", text)
        self.assertIn("Architecture: all\n", text)
        self.assertIn("python3-gi", text)
        self.assertIn("gir1.2-gtk-4.0", text)
        self.assertIn("Maintainer: A <a@b.c>\n", text)
        self.assertTrue(text.endswith("\n"))


class PackageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.root = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        self.project = load_project(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_read_pyproject(self):
        self.assertEqual(read_pyproject(self.root), ("0.1.0", "My App GTK 4 desktop application"))

    def test_missing_version(self):
        (self.root / "pyproject.toml").write_text("[project]\nname = 'x'\n")
        with self.assertRaises(QuicklyError):
            read_pyproject(self.root)

    def test_requires_debian_configuration(self):
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "demo"\nversion = "1.0"\ndescription = "Demo"\n'
        )
        with self.assertRaisesRegex(QuicklyError, "tool.quickly.debian"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_reads_project_dependencies_and_version(self):
        path = self.root / "pyproject.toml"
        content = path.read_text().replace('version = "0.1.0"', 'version = "2.4.0"')
        content = content.replace('"python3-gi", "gir1.2-gtk-4.0"', '"custom-runtime (>= 2)"')
        path.write_text(content)
        config = package_config(self.root, self.project, "Test <t@example.com>")
        self.assertEqual(config.version, "2.4.0")
        self.assertIn("custom-runtime (>= 2)", config.depends)
        self.assertNotIn("python3-gi", config.depends)

    def test_selected_license_is_in_copyright(self):
        root = create_project("ubuntu-application", "licensed", self.tmp, use_git=False,
                              license_identifier="MIT")
        config = package_config(root, load_project(root), "Test <t@example.com>")
        self.assertEqual(config.license, "MIT")
        self.assertIn("License: Expat", copyright_text(config))
        self.assertIn("Permission is hereby granted", copyright_text(config))

    def test_source_archive_excludes_build_output(self):
        (self.root / "dist").mkdir()
        (self.root / "dist/old.deb").write_text("old")
        (self.root / ".env").write_text("local")
        archive = build_source_archive(self.root, self.project, "Test <t@example.com>")
        with tarfile.open(archive) as source:
            names = source.getnames()
        self.assertIn("my-app-0.1.0/pyproject.toml", names)
        self.assertIn("my-app-0.1.0/CHANGELOG.md", names)
        self.assertFalse(any("/dist/" in name or name.endswith("/.env") for name in names))

    @unittest.skipUnless(shutil.which("dpkg-deb"), "dpkg-deb not available")
    def test_build_deb(self):
        deb = build_deb(self.root, self.project, maintainer="Test <t@example.com>")
        self.assertEqual(deb.name, "my-app_0.1.0_all.deb")
        self.assertTrue(deb.is_file())

        info = subprocess.run(
            ["dpkg-deb", "--info", str(deb)], capture_output=True, text=True, check=True
        ).stdout
        self.assertIn("Package: my-app", info)
        self.assertIn("Maintainer: Test <t@example.com>", info)

        listing = subprocess.run(
            ["dpkg-deb", "--contents", str(deb)], capture_output=True, text=True, check=True
        ).stdout
        for path in [
            "./usr/bin/my-app",
            "./usr/lib/python3/dist-packages/my_app/app.py",
            "./usr/lib/python3/dist-packages/my_app/ui/main.ui",
            "./usr/share/applications/my-app.desktop",
        ]:
            self.assertIn(path, listing)
        self.assertNotIn("__pycache__", listing)
        self.assertRegex(listing, r"-rwxr-xr-x root/root .* \./usr/bin/my-app")
        self.assertIn("./usr/share/doc/my-app/copyright", listing)
        self.assertIn("./usr/share/doc/my-app/changelog.gz", listing)



    def test_invalid_debian_name(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('name = "my-app"', 'name = "My App"', 1))
        with self.assertRaisesRegex(QuicklyError, "invalid Debian package name"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_invalid_debian_version(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('version = "0.1.0"', 'version = "bad version"', 1))
        with self.assertRaisesRegex(QuicklyError, "invalid Debian version"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_missing_maintainer(self):
        from unittest import mock
        from quickly.commands import package as pkgcmd
        path = self.root / "pyproject.toml"
        text = path.read_text()
        # ensure no maintainer in debian table
        path.write_text(text)
        with mock.patch.object(pkgcmd, "git_maintainer", return_value=""):
            with self.assertRaisesRegex(QuicklyError, "set tool.quickly.debian.maintainer"):
                pkgcmd.package_config(self.root, self.project, None)

    def test_invalid_maintainer_format(self):
        with self.assertRaisesRegex(QuicklyError, "maintainer must be 'Name <email>'"):
            package_config(self.root, self.project, "Bad Maintainer")

    def test_invalid_depends_type(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace(
            'depends = ["python3 (>= 3.10)", "python3-gi", "gir1.2-gtk-4.0"]',
            'depends = "python3-gi"'))
        with self.assertRaisesRegex(QuicklyError, "depends must be a list of strings"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_invalid_architecture(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('architecture = "all"', 'architecture = "ALL BAD"', 1))
        with self.assertRaisesRegex(QuicklyError, "invalid Debian architecture"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_missing_gui_entry_point(self):
        path = self.root / "pyproject.toml"
        text = path.read_text().replace('[project.gui-scripts]\nmy-app = "my_app.app:main"\n', '')
        path.write_text(text)
        with self.assertRaisesRegex(QuicklyError, "application entry point"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_command_line_entry_point(self):
        path = self.root / "pyproject.toml"
        original = path.read_text()
        path.write_text(original.replace("[project.gui-scripts]", "[project.scripts]"))
        config = package_config(self.root, self.project, "Test <t@example.com>")
        self.assertEqual(config.entry_point, "my_app.app:main")
        # A helper command does not replace the graphical application.
        path.write_text(original.replace("[project.gui-scripts]",
                                         '[project.scripts]\nmy-app-helper = "my_app.helper:main"\n\n[project.gui-scripts]'))
        self.assertEqual(package_config(self.root, self.project, "Test <t@example.com>").entry_point, "my_app.app:main")
        path.write_text(original.replace('[project.gui-scripts]\nmy-app = "my_app.app:main"\n', "")
                        .replace('dependencies = []', 'dependencies = []\nscripts = "my_app.app:main"'))
        with self.assertRaisesRegex(QuicklyError, "must be a table"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_library_has_no_launcher(self):
        path = self.root / "pyproject.toml"
        original = path.read_text()
        path.write_text(original.replace("[tool.quickly.debian]", "[tool.quickly.debian]\nlibrary = true"))
        with self.assertRaisesRegex(QuicklyError, "library has no entry point"):
            package_config(self.root, self.project, "Test <t@example.com>")
        text = original.replace('[project.gui-scripts]\nmy-app = "my_app.app:main"\n', "")
        text = text.replace('desktop-file = "my-app.desktop"\n', "")
        path.write_text(text.replace("[tool.quickly.debian]", '[tool.quickly.debian]\nlibrary = "yes"'))
        with self.assertRaisesRegex(QuicklyError, "must be true or false"):
            package_config(self.root, self.project, "Test <t@example.com>")
        path.write_text(text.replace("[tool.quickly.debian]", "[tool.quickly.debian]\nlibrary = true"))
        config = package_config(self.root, self.project, "Test <t@example.com>")
        self.assertEqual((config.name, config.binary, config.entry_point), ("my-app", "python3-my-app", None))
        if shutil.which("dpkg-deb"):
            deb = build_deb(self.root, self.project, "Test <t@example.com>")
            self.assertEqual(deb.name, "python3-my-app_0.1.0_all.deb")
            files = subprocess.run(["dpkg-deb", "-c", str(deb)], capture_output=True, text=True, check=True).stdout
            self.assertIn("dist-packages/my_app/__init__.py", files)
            self.assertIn("usr/share/doc/python3-my-app/changelog.gz", files)
            self.assertNotIn("usr/bin", files)
            fields = subprocess.run(["dpkg-deb", "-f", str(deb)], capture_output=True, text=True, check=True).stdout
            self.assertIn("Package: python3-my-app\nSource: my-app\n", fields)
        write_debian_files(self.root, PpaConfig("me/test", "noble", "0.1.0-0ppa1", "0.1.0", None, config))
        control = (self.root / "debian/control").read_text()
        self.assertIn("Source: my-app\n", control)
        self.assertIn("Package: python3-my-app\n", control)
        self.assertIn("debian/python3-my-app/usr/lib/python3", (self.root / "debian/rules").read_text())
        self.assertNotIn("usr/bin/my-app", (self.root / "debian/rules").read_text())
        self.assertFalse((self.root / "debian/launcher").exists())

    def test_invalid_gui_entry_point(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('my-app = "my_app.app:main"', 'my-app = "bad entry"'))
        with self.assertRaisesRegex(QuicklyError, "invalid entry point"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_missing_license_file_for_selected_license(self):
        root = create_project("ubuntu-application", "lic-app", self.tmp, use_git=False, license_identifier="MIT")
        project = load_project(root)
        (root / "LICENSE").unlink()
        with self.assertRaisesRegex(QuicklyError, "file not found|needs a LICENSE file"):
            package_config(root, project, "Test <t@example.com>")

    def test_missing_desktop_file(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('desktop-file = "my-app.desktop"', 'desktop-file = "missing.desktop"'))
        with self.assertRaisesRegex(QuicklyError, "desktop-file file not found"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_source_exclude_must_be_list(self):
        path = self.root / "pyproject.toml"
        text = path.read_text()
        if 'source-exclude' in text:
            text = text.replace('source-exclude = [".env", ".env.*"]', 'source-exclude = "nope"')
        else:
            text = text.replace('[tool.quickly.debian]', '[tool.quickly.debian]\nsource-exclude = "nope"', 1)
        path.write_text(text)
        with self.assertRaisesRegex(QuicklyError, "source-exclude must be a list"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_read_config_missing_project_table(self):
        (self.root / "pyproject.toml").write_text("[tool]\n")
        with self.assertRaisesRegex(QuicklyError, "needs a \\[project\\] table"):
            read_pyproject(self.root)

    def test_read_config_invalid_toml(self):
        (self.root / "pyproject.toml").write_text("not = [toml")
        with self.assertRaisesRegex(QuicklyError, "cannot read"):
            read_pyproject(self.root)


class PackageHelpersTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.root = create_project("ubuntu-application", "my-app", self.tmp, use_git=False)
        self.project = load_project(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_release_notes_missing_section(self):
        (self.root / "CHANGELOG.md").write_text("## 9.9.9\n- x\n")
        config = package_config(self.root, self.project, "Test <t@example.com>")
        with self.assertRaisesRegex(QuicklyError, "needs a '0.1.0' or 'Unreleased' section"):
            from quickly.commands.package import release_notes
            release_notes(config)

    def test_release_notes_unreleased_fallback(self):
        (self.root / "CHANGELOG.md").write_text("## Unreleased\n\n- First thing\n")
        config = package_config(self.root, self.project, "Test <t@example.com>")
        from quickly.commands.package import release_notes
        self.assertEqual(release_notes(config), ["First thing"])

    def test_release_notes_empty_body(self):
        # A section with only a subheading yields no note lines.
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0\n\n### Notes\n", encoding="utf-8")
        config = package_config(self.root, self.project, "Test <t@example.com>")
        from quickly.commands.package import release_notes
        self.assertEqual(release_notes(config), ["No release notes recorded."])

    def test_copyright_text_custom_license(self):
        from quickly.commands.package import copyright_text as ctext
        license_file = self.root / "LICENSE"
        license_file.write_text("Custom license text\n", encoding="utf-8")
        config = package_config(self.root, self.project, "Test <t@example.com>")
        config = config.__class__(**{**config.__dict__, "license": "My-Custom", "license_file": license_file})
        text = ctext(config)
        self.assertIn("License: My-Custom", text)
        self.assertIn("Custom license text", text)

    def test_copyright_text_no_license(self):
        from quickly.commands.package import copyright_text as ctext
        config = package_config(self.root, self.project, "Test <t@example.com>")
        config = config.__class__(**{**config.__dict__, "license": "unlicensed", "license_file": None})
        text = ctext(config)
        self.assertIn("No license has been selected", text)

    def test_git_maintainer_no_git(self):
        from unittest import mock
        from quickly.commands.package import git_maintainer
        with mock.patch("quickly.commands.package.shutil.which", return_value=None):
            self.assertEqual(git_maintainer(self.root), "")

    def test_git_maintainer_reads_git_config(self):
        from unittest import mock
        from quickly.commands.package import git_maintainer
        def fake_run(cmd, **kwargs):
            key = cmd[-1]
            values = {"user.name": "Jane", "user.email": "jane@example.com"}
            out = values.get(key, "")
            return mock.Mock(returncode=0 if out else 1, stdout=out + ("\n" if out else ""))
        with mock.patch("quickly.commands.package.shutil.which", return_value="/usr/bin/git"):
            with mock.patch("quickly.commands.package.subprocess.run", side_effect=fake_run):
                self.assertEqual(git_maintainer(self.root), "Jane <jane@example.com>")

    def test_project_file_rejects_absolute_and_parent(self):
        from quickly.commands.package import project_file
        with self.assertRaisesRegex(QuicklyError, "must be a path within the project"):
            project_file(self.root, "/etc/passwd", "desktop-file")
        with self.assertRaisesRegex(QuicklyError, "must be a path within the project"):
            project_file(self.root, "../x", "desktop-file")

    def test_single_line_rejects_empty_and_newline(self):
        from quickly.commands.package import single_line
        with self.assertRaisesRegex(QuicklyError, "must be a nonempty single line"):
            single_line("", "field")
        with self.assertRaisesRegex(QuicklyError, "must be a nonempty single line"):
            single_line("a\nb", "field")

    def test_run_json_with_mocked_build(self):
        from io import StringIO
        from unittest import mock
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        from quickly.commands.package import run

        args = SimpleNamespace(json=True, maintainer="Test <t@example.com>", source=True)
        deb = self.root / "dist" / "my-app_0.1.0_all.deb"
        tar = self.root / "dist" / "my-app-0.1.0.tar.gz"
        deb.parent.mkdir(exist_ok=True)
        deb.write_text("deb")
        tar.write_text("tar")
        with mock.patch("quickly.commands.package.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.package.load_project", return_value=self.project):
                with mock.patch("quickly.commands.package.build_deb", return_value=deb) as bdeb:
                    with mock.patch("quickly.commands.package.build_source_archive", return_value=tar) as bsrc:
                        with redirect_stdout(StringIO()):
                            result = run(args)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(len(result.created), 2)
        bdeb.assert_called_once()
        bsrc.assert_called_once()

    def test_build_deb_missing_dpkg_deb(self):
        from unittest import mock
        from quickly.commands.package import build_deb
        with mock.patch("quickly.commands.package.shutil.which", return_value=None):
            with self.assertRaisesRegex(QuicklyError, "dpkg-deb not found"):
                build_deb(self.root, self.project, "Test <t@example.com>")

    def test_git_maintainer_git_exists_but_no_identity(self):
        from unittest import mock
        from quickly.commands.package import git_maintainer
        fake = mock.Mock(returncode=1, stdout="")
        with mock.patch("quickly.commands.package.shutil.which", return_value="/usr/bin/git"):
            with mock.patch("quickly.commands.package.subprocess.run", return_value=fake):
                self.assertEqual(git_maintainer(self.root), "")

    def test_project_file_none(self):
        from quickly.commands.package import project_file
        self.assertIsNone(project_file(self.root, None, "desktop-file"))

    def test_invalid_long_description(self):
        path = self.root / "pyproject.toml"
        text = path.read_text().replace(
            'long-description = "My App is a GTK 4 Python application."',
            'long-description = ""')
        path.write_text(text)
        with self.assertRaisesRegex(QuicklyError, "long-description must contain text"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_license_identifier_without_license_file(self):
        # no LICENSE file, but project metadata declares a license string
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text().replace('dependencies = []', 'dependencies = []\nlicense = "MIT"', 1))
        if (self.root / "LICENSE").exists():
            (self.root / "LICENSE").unlink()
        with self.assertRaisesRegex(QuicklyError, "needs a LICENSE file for packaging"):
            package_config(self.root, self.project, "Test <t@example.com>")

    def test_copyright_fallback_to_authors_and_default(self):
        path = self.root / "pyproject.toml"
        # add authors, no copyright option
        text = path.read_text().replace('description = "My App GTK 4 desktop application"',
                                        'description = "My App GTK 4 desktop application"\nauthors = [{name = "Jane Doe"}]')
        path.write_text(text)
        config = package_config(self.root, self.project, "Test <t@example.com>")
        self.assertEqual(config.copyright, "Jane Doe")
        # no authors
        text2 = (self.root / "pyproject.toml").read_text().replace('authors = [{name = "Jane Doe"}]', 'authors = []')
        (self.root / "pyproject.toml").write_text(text2)
        config2 = package_config(self.root, self.project, "Test <t@example.com>")
        self.assertEqual(config2.copyright, "See source files for copyright holders")

    def test_build_control_minimal(self):
        from quickly.commands.package import build_control
        text = build_control("my_app", "1.0", "Desc", "A <a@b.c>")
        self.assertNotIn("Depends:", text)
        self.assertIn("Description: Desc\n", text)

    def test_release_notes_no_changelog(self):
        from quickly.commands.package import release_notes
        config = package_config(self.root, self.project, "Test <t@example.com>")
        config = config.__class__(**{**config.__dict__, "changelog": None})
        self.assertEqual(release_notes(config), ["Local package build."])

    def test_copyright_text_gpl_common_license(self):
        from quickly.commands.package import copyright_text as ctext
        config = package_config(self.root, self.project, "Test <t@example.com>")
        license_file = self.root / "LICENSE"
        license_file.write_text("GPL text\n", encoding="utf-8")
        config = config.__class__(**{**config.__dict__, "license": "GPL-3.0-or-later", "license_file": license_file})
        text = ctext(config)
        self.assertIn("License: GPL-3+", text)
        self.assertIn("/usr/share/common-licenses/GPL-3", text)

    def test_copyright_text_bad_license_name_becomes_custom(self):
        from quickly.commands.package import copyright_text as ctext
        config = package_config(self.root, self.project, "Test <t@example.com>")
        config = config.__class__(**{**config.__dict__, "license": "Bad License!", "license_file": None})
        text = ctext(config)
        self.assertIn("License: custom", text)

    def test_stage_missing_package_dir(self):
        from quickly.commands.package import stage
        config = package_config(self.root, self.project, "Test <t@example.com>")
        bad_project = dict(self.project)
        bad_project["pkg"] = "missing_pkg"
        with tempfile.TemporaryDirectory() as tmp:
            staging = Path(tmp) / "pkgroot"
            staging.mkdir()
            with self.assertRaisesRegex(QuicklyError, "package directory 'missing_pkg' not found"):
                stage(self.root, bad_project, staging, config, "control")

    def test_stage_copies_locale_and_license(self):
        from quickly.commands.package import stage, build_control
        # add license file and locale .mo
        (self.root / "LICENSE").write_text("license\n", encoding="utf-8")
        mo = self.root / "po" / "locale" / "fi" / "LC_MESSAGES" / "my_app.mo"
        mo.parent.mkdir(parents=True, exist_ok=True)
        mo.write_bytes(b"fake")
        config = package_config(self.root, self.project, "Test <t@example.com>")
        control = build_control(config.name, config.version, config.description, config.maintainer)
        with tempfile.TemporaryDirectory() as tmp:
            staging = Path(tmp) / "pkgroot"
            staging.mkdir()
            stage(self.root, self.project, staging, config, control)
            self.assertTrue((staging / "usr/share/locale/fi/LC_MESSAGES/my_app.mo").is_file())
            self.assertTrue((staging / "usr/share/doc/my-app/LICENSE").is_file())

    def test_build_deb_failure(self):
        from unittest import mock
        from quickly.commands.package import build_deb
        fake = mock.Mock(returncode=1, stderr="boom\n", stdout="")
        with mock.patch("quickly.commands.package.shutil.which", return_value="/usr/bin/dpkg-deb"):
            with mock.patch("quickly.commands.package.subprocess.run", return_value=fake):
                with self.assertRaisesRegex(QuicklyError, "dpkg-deb failed"):
                    build_deb(self.root, self.project, "Test <t@example.com>")

    def test_run_without_source(self):
        from io import StringIO
        from unittest import mock
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        from quickly.commands.package import run

        args = SimpleNamespace(json=False, maintainer="Test <t@example.com>", source=False)
        deb = self.root / "dist" / "my-app_0.1.0_all.deb"
        deb.parent.mkdir(exist_ok=True)
        deb.write_text("deb")
        with mock.patch("quickly.commands.package.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.package.load_project", return_value=self.project):
                with mock.patch("quickly.commands.package.build_deb", return_value=deb) as bdeb:
                    with redirect_stdout(StringIO()):
                        result = run(args)
        self.assertEqual(result, 0)
        bdeb.assert_called_once()


if __name__ == "__main__":
    unittest.main()
