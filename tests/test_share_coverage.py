# SPDX-License-Identifier: GPL-3.0-or-later
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from quickly.commands.new import create_project
from quickly.commands.share import ppa_config, run, run_tool, share_ppa, write_debian_files
from quickly.errors import QuicklyError
from quickly.project import load_project


def base_args(**overrides):
    args = dict(
        json=False, dry_run=False, yes=False, target="ppa", ppa="lahtis/quickly",
        distribution="noble", package_version="0.1.0-1", signing_key=None,
        maintainer="Test <t@example.com>",
    )
    args.update(overrides)
    return SimpleNamespace(**args)


class ShareCoverageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", Path(self.temp.name), use_git=False)
        self.project = load_project(self.root)

    def test_invalid_target(self):
        with self.assertRaisesRegex(QuicklyError, "select a publishing target"):
            run(base_args(target="nope", ppa=None))

    def test_ppa_config_invalid_structure(self):
        path = self.root / "pyproject.toml"
        path.write_text(path.read_text() + "\n[tool.quickly.share]\nppa = 'bad'\n")
        with self.assertRaisesRegex(QuicklyError, "tool.quickly.share.ppa must be a table"):
            ppa_config(self.root, self.project, base_args())

    def test_write_debian_files_rejects_existing_debian_dir(self):
        config = ppa_config(self.root, self.project, base_args())
        (self.root / "debian").mkdir()
        with self.assertRaisesRegex(QuicklyError, "already contains debian/"):
            write_debian_files(self.root, config)

    def test_write_debian_files_missing_package_dir(self):
        config = ppa_config(self.root, self.project, base_args())
        bad = dict(self.project)
        bad["pkg"] = "missing_pkg"
        with mock.patch("quickly.commands.share.load_project", return_value=bad):
            with self.assertRaisesRegex(QuicklyError, "Python package directory '.*' not found"):
                write_debian_files(self.root, config)

    def test_write_debian_files_includes_desktop_license_and_locale(self):
        config = ppa_config(self.root, self.project, base_args())
        (self.root / "LICENSE").write_text("license\n", encoding="utf-8")
        mo = self.root / "po" / "locale" / "fi" / "LC_MESSAGES" / "my_app.mo"
        mo.parent.mkdir(parents=True, exist_ok=True)
        mo.write_bytes(b"fake")
        # reload config so license_file is picked up
        config = ppa_config(self.root, self.project, base_args())
        write_debian_files(self.root, config)
        rules = (self.root / "debian" / "rules").read_text()
        self.assertIn("applications/my-app.desktop", rules)
        self.assertIn("share/doc/my-app/LICENSE", rules)
        self.assertIn("share/locale/fi/LC_MESSAGES/my_app.mo", rules)

    def test_run_tool_oserror(self):
        with mock.patch("quickly.commands.share.subprocess.run", side_effect=OSError("nope")):
            with self.assertRaisesRegex(QuicklyError, "cannot run tool"):
                run_tool(["tool"], self.root)

    def test_share_output_exists(self):
        args = base_args(dry_run=False, yes=True)
        config = ppa_config(self.root, self.project, args)
        output = self.root / "dist/ppa" / f"{config.package.name}_{config.version.replace(':', '%3a')}_{config.distribution}"
        output.mkdir(parents=True)
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with self.assertRaisesRegex(QuicklyError, "output directory already exists"):
                        share_ppa(args)

    def test_share_missing_tool(self):
        args = base_args(dry_run=False, yes=True)
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with mock.patch("quickly.commands.share.shutil.which", return_value=None):
                        with self.assertRaisesRegex(QuicklyError, "required for PPA publishing|dput was not found"):
                            share_ppa(args)

    def test_share_confirmation_eof(self):
        args = base_args(dry_run=False, yes=False)
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with mock.patch("quickly.commands.share.shutil.which", return_value="/usr/bin/fake"):
                        with mock.patch("builtins.input", side_effect=EOFError):
                            with self.assertRaisesRegex(QuicklyError, "confirmation required"):
                                share_ppa(args)

    def test_share_confirmation_cancelled(self):
        args = base_args(dry_run=False, yes=False)
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with mock.patch("quickly.commands.share.shutil.which", return_value="/usr/bin/fake"):
                        with mock.patch("builtins.input", return_value="n"):
                            result = share_ppa(args)
        self.assertEqual(result, 0)

    def test_share_failure_non_json_prints_error(self):
        args = base_args(dry_run=False, yes=True)
        def which(name):
            return f"/usr/bin/{name}"
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with mock.patch("quickly.commands.share.shutil.which", side_effect=which):
                        with mock.patch("quickly.commands.share.build_source_package", side_effect=QuicklyError("boom")):
                            err = mock.patch("sys.stderr", new_callable=lambda: __import__('io').StringIO())
                            with err as stderr:
                                result = share_ppa(args)
        self.assertEqual(result, 1)
        self.assertIn("boom", stderr.getvalue())



    def test_multi_series_dry_run_json(self):
        args = base_args(dry_run=True, yes=False, json=True, distribution="noble,resolute", package_version=None)
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    result = share_ppa(args)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.data["distribution"], "noble,resolute")
        self.assertEqual(len(result.data["series"]), 2)
        self.assertEqual(result.data["series"][0]["distribution"], "noble")
        self.assertIn("~noble1", result.data["series"][0]["version"])
        self.assertEqual(result.data["series"][1]["distribution"], "resolute")

    def test_multi_series_rejects_explicit_version(self):
        args = base_args(distribution="noble,resolute", package_version="0.1.0-1")
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    with self.assertRaisesRegex(QuicklyError, "multiple Ubuntu series require automatic versioning"):
                        share_ppa(args)

    def test_single_series_keeps_default_version(self):
        args = base_args(dry_run=True, yes=False, json=True, distribution="noble")
        with mock.patch("quickly.commands.share.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.share.load_project", return_value=self.project):
                with mock.patch("quickly.commands.share.release.clean_commit", return_value="abc"):
                    result = share_ppa(args)
        self.assertEqual(result.data["version"], "0.1.0-1")
        self.assertEqual(len(result.data["series"]), 1)


if __name__ == "__main__":
    unittest.main()
