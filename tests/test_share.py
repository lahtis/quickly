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
from types import SimpleNamespace
from unittest.mock import patch

from quickly.cli import main
from quickly.commands.new import create_project
from quickly.commands.release import clean_commit
from quickly.commands.share import build_source_package, ppa_config, write_orig_archive
from quickly.errors import QuicklyError
from quickly.project import load_project


@unittest.skipUnless(shutil.which("git"), "git is required")
class ShareTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.root = create_project("ubuntu-application", "my-app", self.parent, use_git=False)
        config = self.root / "pyproject.toml"
        with config.open("a") as stream:
            stream.write('\n[tool.quickly.share.ppa]\nname = "example/my-ppa"\ndistribution = "noble"\n')
        for args in (
            ("init", "-q"), ("config", "user.name", "Example Developer"),
            ("config", "user.email", "dev@example.com"), ("config", "commit.gpgsign", "false"),
            ("add", "."), ("commit", "-qm", "Initial"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(["share", *args, "--json"])
        return code, json.loads(out.getvalue())

    def fake_tools(self, fail=False):
        directory = self.parent / "bin"
        directory.mkdir()
        for name, body in (
            ("debsign", "exit 0"),
            ("dput", "exit 1" if fail else f"touch '{self.parent / 'uploaded'}'"),
        ):
            path = directory / name
            path.write_text(f"#!/bin/sh\n{body}\n")
            path.chmod(0o755)
        return dict(os.environ, PATH=str(directory) + os.pathsep + os.environ["PATH"])

    def test_preview_aliases_and_overrides(self):
        first = self.cli("ppa", "--dry-run")
        second = self.cli("--ppa", "--dry-run")
        self.assertEqual(first, second)
        self.assertEqual(first[1]["data"]["target"], "example/my-ppa")
        code, result = self.cli("ppa", "--ppa", "team/other", "--distribution", "jammy",
                                "--package-version", "0.1.0-0ppa2")
        self.assertEqual(code, 1)
        code, result = self.cli("ppa", "--dry-run", "--ppa", "team/other",
                                "--distribution", "jammy", "--package-version", "0.1.0-0ppa2")
        self.assertEqual(code, 0)
        self.assertEqual(result["data"]["version"], "0.1.0-0ppa2")
        self.assertEqual(result["data"]["target"], "team/other")
        self.assertFalse((self.root / "dist").exists())

    def test_confirmation_and_validation(self):
        self.assertEqual(self.cli("ppa")[0], 1)
        self.assertEqual(self.cli("other", "--ppa", "--dry-run")[0], 1)
        self.assertEqual(self.cli("ppa", "--dry-run", "--ppa", "bad")[0], 1)
        self.assertEqual(self.cli("ppa", "--dry-run", "--package-version", "9.0-1")[0], 1)
        (self.root / "untracked").touch()
        message = self.cli("ppa", "--dry-run")[1]["message"]
        self.assertIn("not clean", message)
        self.assertIn("untracked", message)
        self.assertIn("git stash -u", message)

    def test_cancel_does_not_build_or_upload(self):
        with patch("quickly.commands.share.shutil.which", return_value="/usr/bin/tool"), \
             patch("builtins.input", return_value="n"), patch("quickly.commands.share.build_source_package") as build, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["share", "ppa"]), 0)
        build.assert_not_called()
        self.assertFalse((self.root / "dist").exists())

    def test_invalid_config_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--ppa", "bad")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("PPA name must be OWNER/NAME", result["message"])

    def test_missing_config_returns_json_error(self):
        config = self.root / "pyproject.toml"
        text = config.read_text(encoding="utf-8")
        config.write_text(text.replace('[tool.quickly.share.ppa]', '[tool.quickly.share.other]'), encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "config"], cwd=self.root, check=True, capture_output=True)
        code, result = self.cli("ppa", "--dry-run")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("PPA name", result["message"])

    def test_dry_run_json_payload_fields(self):
        code, result = self.cli("ppa", "--dry-run")
        self.assertEqual(code, 0)
        data = result["data"]
        self.assertEqual(result["status"], "ok")
        self.assertEqual(data["target"], "example/my-ppa")
        self.assertEqual(data["distribution"], "noble")
        self.assertEqual(data["upload_state"], "preview")
        self.assertIn("version", data)
        self.assertIsInstance(data["commit"], str)
        self.assertIn("ppa_url", data)
        self.assertIn("output_directory", data)
        self.assertEqual(result["created"], [])
        self.assertEqual(result["modified"], [])

    def test_invalid_distribution_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--distribution", "Bad Series")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("distribution", result["message"].lower())

    def test_invalid_version_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--package-version", "9.0-1")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("version", result["message"].lower())

    def test_version_without_revision_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--package-version", "0.1.0")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("revision", result["message"].lower())

    def test_invalid_signing_key_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--signing-key", "bad\nkey")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("signing-key", result["message"])

    def test_blank_signing_key_returns_json_error(self):
        code, result = self.cli("ppa", "--dry-run", "--signing-key", " ")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("signing-key", result["message"])

    def test_run_tool_error_reports_tool_name_and_output_only(self):
        from quickly.commands.share import run_tool
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(QuicklyError) as err:
                run_tool(["sh", "-c", "echo details >&2; exit 1"], Path(d))
        message = str(err.exception)
        self.assertIn("sh failed:", message)
        self.assertIn("details", message)
        self.assertNotIn("echo details", message)

    def test_invalid_ppa_config_table_returns_json_error(self):
        config = self.root / "pyproject.toml"
        config.write_text(config.read_text().replace('[tool.quickly.share.ppa]', '[tool.quickly.share]\nppa = "bad"'), encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "config"], cwd=self.root, check=True, capture_output=True)
        code, result = self.cli("ppa", "--dry-run")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertIn("must be a table", result["message"])

    def test_missing_upload_tool_is_reported(self):
        which = shutil.which
        with patch("quickly.commands.share.shutil.which",
                   side_effect=lambda name: (
                       None if name == "dput" else
                       "/usr/bin/tool" if name in ("dpkg-buildpackage", "dpkg-source", "dh", "make", "debsign")
                       else which(name)
                   )):
            code, result = self.cli("ppa", "--yes")
        self.assertEqual(code, 1)
        self.assertEqual(result["message"], "dput was not found. Install it with: sudo apt install dput")
        self.assertFalse((self.root / "dist").exists())

    def test_orig_archive_metadata_is_reproducible(self):
        source = self.parent / "file"
        source.write_text("same content")
        outputs = []
        for timestamp in (100, 200):
            os.utime(source, (timestamp, timestamp))
            archive = self.parent / f"input-{timestamp}.tar.gz"
            with tarfile.open(archive, "w:gz") as stream:
                stream.add(source, arcname="app/file")
            output = self.parent / f"output-{timestamp}.tar.gz"
            write_orig_archive(archive, output)
            outputs.append(output.read_bytes())
        self.assertEqual(*outputs)

    @unittest.skipUnless(shutil.which("dpkg-buildpackage") and shutil.which("dh"), "Debian build tools required")
    def test_real_source_package(self):
        args = SimpleNamespace(ppa="", distribution=None, package_version=None,
                               signing_key=None, maintainer=None)
        project = load_project(self.root)
        config = ppa_config(self.root, project, args)
        with tempfile.TemporaryDirectory() as directory:
            files, changes = build_source_package(
                self.root, project, config, Path(directory), clean_commit(self.root)
            )
            self.assertTrue(changes.is_file())
            self.assertTrue(any(path.suffix == ".dsc" for path in files))
            self.assertTrue(any(path.name.endswith(".orig.tar.gz") for path in files))
            self.assertTrue(any(path.name.endswith(".debian.tar.xz") for path in files))
            self.assertIn("noble", changes.read_text())
            self.assertIn(".orig.tar.gz", changes.read_text())

    @unittest.skipUnless(shutil.which("dpkg-buildpackage") and shutil.which("dh"), "Debian build tools required")
    def test_simulated_upload_and_failure(self):
        env = self.fake_tools()
        with patch.dict(os.environ, env, clear=True):
            code, result = self.cli("ppa", "--yes")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["upload_state"], "uploaded")
        self.assertEqual(result["data"]["target"], "example/my-ppa")
        self.assertEqual(result["data"]["distribution"], "noble")
        self.assertIn("version", result["data"])
        self.assertIn("commit", result["data"])
        self.assertIn("ppa_url", result["data"])
        self.assertIn("output_directory", result["data"])
        self.assertTrue((self.parent / "uploaded").exists())
        self.assertTrue(all(Path(path).is_file() for path in result["created"]))
        # A second version uses the failing simulated uploader.
        (self.parent / "bin/dput").write_text("#!/bin/sh\nexit 1\n")
        with patch.dict(os.environ, env, clear=True):
            code, result = self.cli("ppa", "--yes", "--package-version", "0.1.0-0ppa2")
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["data"]["upload_state"], "failed")
        self.assertEqual(result["data"]["target"], "example/my-ppa")
        self.assertIn("ppa_url", result["data"])
        self.assertTrue(result["message"])
        self.assertTrue(all(Path(path).is_file() for path in result["created"]))
