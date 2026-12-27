# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly.errors import QuicklyError
from quickly.git import git, repository_root


class GitTest(unittest.TestCase):
    def test_git_missing(self):
        with mock.patch("quickly.git.shutil.which", return_value=None):
            with self.assertRaisesRegex(QuicklyError, "git is required"):
                git(Path("/tmp"), "status")

    def test_git_oserror(self):
        with mock.patch("quickly.git.shutil.which", return_value="/usr/bin/git"):
            with mock.patch("quickly.git.subprocess.run", side_effect=OSError("nope")):
                with self.assertRaisesRegex(QuicklyError, "cannot run git"):
                    git(Path("/tmp"), "status")

    def test_git_failure_checked(self):
        fake = mock.Mock(returncode=1, stderr="bad\n", stdout="")
        with mock.patch("quickly.git.shutil.which", return_value="/usr/bin/git"):
            with mock.patch("quickly.git.subprocess.run", return_value=fake):
                with self.assertRaisesRegex(QuicklyError, "git status failed: bad"):
                    git(Path("/tmp"), "status")

    def test_repository_root_mismatch(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            fake = mock.Mock(returncode=0, stdout=b + "\n", stderr="")
            with mock.patch("quickly.git.git", return_value=fake):
                with self.assertRaisesRegex(QuicklyError, "repository root"):
                    repository_root(Path(a))

    def test_repository_root_success(self):
        with tempfile.TemporaryDirectory() as a:
            fake = mock.Mock(returncode=0, stdout=a + "\n", stderr="")
            with mock.patch("quickly.git.git", return_value=fake):
                self.assertEqual(repository_root(Path(a)), Path(a))


if __name__ == "__main__":
    unittest.main()
