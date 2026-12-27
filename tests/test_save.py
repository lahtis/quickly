# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.git import git


@unittest.skipUnless(shutil.which("git"), "git is required")
class SaveTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = create_project("ubuntu-application", "my-app", self.temp.name, use_git=False)
        previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        env = {key: value for key, value in os.environ.items()
               if not key.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_", "GIT_CONFIG_"))}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.env = patch.dict(os.environ, env, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.name", "Example Developer")
        git(self.root, "config", "user.email", "dev@example.com")
        git(self.root, "config", "commit.gpgsign", "false")

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = main(["save", *args, "--json"])
        return code, json.loads(out.getvalue()), err.getvalue()

    def test_save_from_subdirectory_and_no_changes(self):
        os.chdir(self.root / "src" / "my_app" / "ui")
        code, result, _ = self.cli("First commit")
        self.assertEqual(code, 0)
        commit = git(self.root, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["saved"], True)
        self.assertEqual(result["data"]["commit"], commit)
        self.assertEqual(result["created"], [])
        self.assertEqual(result["modified"], [])
        self.assertEqual(result["next_steps"], [])
        self.assertEqual(git(self.root, "log", "-1", "--format=%s").stdout.strip(), "First commit")
        code, result, _ = self.cli("No changes")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["data"]["saved"])
        self.assertIsNone(result["data"]["commit"])
        self.assertIn("Nothing to commit", result["message"])

    def test_additions_deletions_and_ignored_files(self):
        self.cli("Initial")
        (self.root / "README.md").unlink()
        (self.root / "new.txt").write_text("new")
        (self.root / "dist").mkdir()
        (self.root / "dist/output").touch()
        self.assertEqual(self.cli("Update")[0], 0)
        paths = git(self.root, "ls-tree", "-r", "--name-only", "HEAD").stdout.splitlines()
        self.assertIn("new.txt", paths)
        self.assertNotIn("README.md", paths)
        self.assertNotIn("dist/output", paths)

    def test_missing_identity_reports_staged_changes(self):
        git(self.root, "config", "--unset", "user.name")
        git(self.root, "config", "--unset", "user.email")
        git(self.root, "config", "user.useConfigOnly", "true")
        code, result, _ = self.cli("Initial")
        self.assertEqual(code, 1)
        self.assertIn("Staged changes may remain", result["message"])
        self.assertIn("git config --global user.name", result["message"])
        self.assertTrue(git(self.root, "diff", "--cached", "--name-only").stdout.strip())

    def test_commit_hook_failure(self):
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\necho hook-failed >&2\nexit 1\n")
        hook.chmod(0o755)
        code, result, _ = self.cli("Initial")
        self.assertEqual(code, 1)
        self.assertIn("hook-failed", result["message"])
        self.assertIn("Staged changes may remain", result["message"])

    def test_staging_failure_and_empty_message(self):
        from quickly.commands import save

        def fail_add(root, *args, **kwargs):
            if args[0] == "add":
                return subprocess.CompletedProcess(args, 1, "", "staging failed")
            return git(root, *args, **kwargs)

        with patch.object(save, "git", side_effect=fail_add):
            code, result, _ = self.cli("Initial")
        self.assertEqual(code, 1)
        self.assertIn("staging failed", result["message"])
        self.assertEqual(self.cli("  ")[0], 1)

    def test_does_not_initialize_git(self):
        shutil.rmtree(self.root / ".git")
        code, result, _ = self.cli("Initial")
        self.assertEqual(code, 1)
        self.assertIn("no Git repository", result["message"])
        self.assertFalse((self.root / ".git").exists())
