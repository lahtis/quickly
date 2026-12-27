# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.commands.release import clean_commit, export_commit, validate_tag
from quickly.errors import QuicklyError


@unittest.skipUnless(shutil.which("git"), "git is required")
class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project(
            "ubuntu-application", "my-app", self.temp.name, use_git=False
        ).resolve()
        self.git("init", "-q")
        self.git("config", "user.name", "Example Developer")
        self.git("config", "user.email", "dev@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "tag.gpgsign", "false")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial project")
        self.previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, self.previous)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(
            io.StringIO()
        ) as err:
            code = main(["release", *args])
        return code, out.getvalue(), err.getvalue()

    def test_preview_cancel_and_dirty_tree(self):
        code, output, _ = self.cli("--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("Tag: v0.1.0", output)
        self.assertFalse((self.root / "dist").exists())
        with patch("builtins.input", return_value="n"):
            self.assertEqual(self.cli()[0], 0)
        self.assertEqual(self.git("tag", "--list"), "")
        (self.root / "new.txt").touch()
        code, _, error = self.cli("--yes")
        self.assertEqual(code, 1)
        self.assertIn("not clean", error)
        self.assertIn("new.txt", error)
        self.assertIn('git add -A && git commit -m "message"', error)
        self.assertIn("git stash -u", error)

    def test_dirty_tree_returns_json_error(self):
        (self.root / "dirty.txt").touch()
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(["release", "--dry-run", "--json"])
        self.assertEqual(code, 1)
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "error")
        self.assertIn("working tree is not clean", result["message"])

    def test_invalid_tag_returns_json_error(self):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(["release", "--dry-run", "--json", "--tag", "bad tag"])
        self.assertEqual(code, 1)
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "error")
        self.assertIn("invalid Git tag", result["message"])

    def test_existing_tag_returns_json_error(self):
        self.git("tag", "v0.1.0")
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(["release", "--dry-run", "--json"])
        self.assertEqual(code, 1)
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "error")
        self.assertIn("already exists", result["message"])

    def test_tag_validation(self):
        with self.assertRaises(QuicklyError):
            validate_tag(self.root, "bad tag")
        self.git("tag", "v0.1.0")
        self.assertEqual(self.cli("--dry-run")[0], 1)
        self.assertEqual(self.cli("--dry-run", "--tag", "custom")[0], 0)

    def test_export_only_committed_files(self):
        (self.root / ".git/info/exclude").write_text("ignored.py\n")
        (self.root / "src" / "my_app" / "ignored.py").touch()
        with tempfile.TemporaryDirectory() as directory:
            snapshot = export_commit(self.root, clean_commit(self.root), Path(directory))
            self.assertTrue((snapshot / "src" / "my_app" / "app.py").is_file())
            self.assertFalse((snapshot / "src" / "my_app" / "ignored.py").exists())

    def test_failed_build_does_not_tag(self):
        with patch("quickly.commands.release.build_deb", side_effect=QuicklyError("build failed")):
            code, _, error = self.cli("--yes")
        self.assertEqual(code, 1)
        self.assertIn("build failed", error)
        self.assertEqual(self.git("tag", "--list"), "")
        self.assertFalse((self.root / "dist").exists())

    @unittest.skipUnless(shutil.which("dpkg-deb"), "dpkg-deb is required")
    def test_release_builds_and_tags_commit(self):
        commit = self.git("rev-parse", "HEAD")
        code, _, error = self.cli("--yes", "--tag", "release-1")
        self.assertEqual(code, 0, error)
        self.assertEqual(self.git("rev-parse", "release-1^{}"), commit)
        self.assertTrue((self.root / "dist/my-app_0.1.0_all.deb").is_file())
        with tarfile.open(self.root / "dist/my-app-0.1.0.tar.gz") as archive:
            self.assertIn("my-app-0.1.0/src/my_app/app.py", archive.getnames())
        self.assertEqual(self.cli("--yes", "--tag", "release-1")[0], 1)
