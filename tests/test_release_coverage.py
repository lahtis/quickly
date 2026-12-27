# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from quickly.commands.new import create_project
from quickly.commands.release import export_commit, run, validate_tag
from quickly.errors import QuicklyError
from quickly.project import load_project


class ReleaseCoverageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", Path(self.temp.name), use_git=False)

    def test_json_requires_dry_run_or_yes(self):
        args = SimpleNamespace(json=True, dry_run=False, yes=False)
        with self.assertRaisesRegex(QuicklyError, "requires --dry-run or --yes"):
            run(args)

    def test_output_already_exists(self):
        args = SimpleNamespace(json=False, dry_run=False, yes=True, maintainer="Test <t@example.com>", tag=None)
        dist = self.root / "dist"
        dist.mkdir()
        (dist / "my-app_0.1.0_all.deb").write_text("old")
        with mock.patch("quickly.commands.release.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.release.load_project", return_value=load_project(self.root)):
                with mock.patch("quickly.commands.release.clean_commit", return_value="abc123"):
                    with mock.patch("quickly.commands.release.validate_tag"):
                        with self.assertRaisesRegex(QuicklyError, "release output already exists"):
                            run(args)

    def test_confirmation_eof(self):
        args = SimpleNamespace(json=False, dry_run=False, yes=False, maintainer="Test <t@example.com>", tag=None)
        with mock.patch("quickly.commands.release.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.release.load_project", return_value=load_project(self.root)):
                with mock.patch("quickly.commands.release.clean_commit", return_value="abc123"):
                    with mock.patch("quickly.commands.release.validate_tag"):
                        with mock.patch("builtins.input", side_effect=EOFError):
                            with self.assertRaisesRegex(QuicklyError, "confirmation required"):
                                run(args)

    def test_confirmation_cancelled(self):
        args = SimpleNamespace(json=False, dry_run=False, yes=False, maintainer="Test <t@example.com>", tag=None)
        with mock.patch("quickly.commands.release.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.release.load_project", return_value=load_project(self.root)):
                with mock.patch("quickly.commands.release.clean_commit", return_value="abc123"):
                    with mock.patch("quickly.commands.release.validate_tag"):
                        with mock.patch("builtins.input", return_value="n"):
                            result = run(args)
        self.assertEqual(result, 0)

    def test_export_commit_rejects_submodules(self):
        fake = mock.Mock(stdout="160000 commit 123\tpath\n")
        with mock.patch("quickly.commands.release.git", return_value=fake):
            with self.assertRaisesRegex(QuicklyError, "does not support Git submodules"):
                export_commit(self.root, "abc", Path(self.temp.name))

    def test_export_commit_rejects_invalid_path(self):
        # craft a tar with a bad member path
        import tarfile, io
        tar_path = Path(self.temp.name) / "commit.tar"
        with tarfile.open(tar_path, "w") as tar:
            info = tarfile.TarInfo(name="../evil.txt")
            data = b"x"
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        def fake_git(root, *args, **kwargs):
            if args[:2] == ("ls-tree", "-r"):
                return mock.Mock(stdout="")
            if args[0] == "archive":
                return mock.Mock(returncode=0, stdout="", stderr="")
            return mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch("quickly.commands.release.git", side_effect=fake_git):
            with self.assertRaisesRegex(QuicklyError, "invalid path in Git archive"):
                export_commit(self.root, "abc", Path(self.temp.name))

    def test_tag_creation_failure(self):
        args = SimpleNamespace(json=False, dry_run=False, yes=True, maintainer="Test <t@example.com>", tag=None)
        fake_tag = mock.Mock(returncode=1, stderr="tag failed")
        deb = self.root / "a.deb"
        tar = self.root / "a.tar.gz"
        deb.write_text("deb")
        tar.write_text("tar")
        with mock.patch("quickly.commands.release.find_project_root", return_value=self.root):
            with mock.patch("quickly.commands.release.load_project", return_value=load_project(self.root)):
                with mock.patch("quickly.commands.release.clean_commit", return_value="abc123"):
                    with mock.patch("quickly.commands.release.validate_tag"):
                        with mock.patch("quickly.commands.release.export_commit", return_value=self.root):
                            with mock.patch("quickly.commands.release.build_deb", return_value=deb):
                                with mock.patch("quickly.commands.release.build_source_archive", return_value=tar):
                                    with mock.patch("quickly.commands.release.git", return_value=fake_tag):
                                        with self.assertRaisesRegex(QuicklyError, "Git tag creation failed"):
                                            run(args)


if __name__ == "__main__":
    unittest.main()
