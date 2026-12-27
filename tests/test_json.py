# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class JsonCliTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.root = self.parent / "my-app"
        self.env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))

    def cli(self, *args, cwd=None, env=None):
        process = subprocess.run(
            [sys.executable, "-m", "quickly", *args], cwd=cwd or self.parent,
            env=env or self.env, capture_output=True, text=True, timeout=15,
        )
        result = json.loads(process.stdout)
        self.assertEqual(result["status"], "ok" if process.returncode == 0 else "error")
        for field in ("created", "modified", "next_steps"):
            self.assertIsInstance(result[field], list)
        return process, result

    def create(self):
        process, result = self.cli("new", "ubuntu-application", "my-app", "--no-git", "--json")
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["created"], [str(self.root)])

    def test_create_add_and_errors(self):
        self.create()
        for rel in ["src/my_app/about.py", "src/my_app/ui/about.ui"]:
            (self.root / rel).unlink()
        process, result = self.cli("--json", "add", "about", cwd=self.root)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(len(result["created"]), 2)
        self.assertTrue(result["next_steps"])
        process, result = self.cli("add", "about", "--json", cwd=self.root)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("overwrite", result["message"])
        process, result = self.cli("unknown", "--json")
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("invalid choice", result["message"])

    def test_help_version_and_interactive_command(self):
        self.assertIn("version", self.cli("--version", "--json")[1]["data"])
        self.assertIn("usage:", self.cli("add", "--help", "--json")[1]["message"])
        process, result = self.cli("tutorial", "--json")
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(result["message"], "tutorial does not support --json in interactive mode")
        self.assertFalse(any(self.parent.iterdir()))

    def test_application_output_and_exit_code(self):
        self.create()
        (self.root / "src" / "my_app" / "__main__.py").write_text(
            "import sys\nprint('application output')\nsys.exit(4)\n"
        )
        process, result = self.cli("run", "--json", "--", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 4)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["data"]["application_exit_code"], 4)
        self.assertEqual(result["message"], "Application exited with status 4.")
        self.assertIn("application output", process.stderr)

    def test_editor_output_and_license(self):
        self.create()
        editor = shlex.join([sys.executable, "-c", "print('editor output')"])
        process, result = self.cli("edit", "--json", cwd=self.root, env=dict(self.env, EDITOR=editor))
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["editor_exit_code"], 0)
        self.assertTrue(result["data"]["files"])
        self.assertTrue(all(path.startswith(str(self.root)) for path in result["data"]["files"]))
        self.assertIn("editor output", process.stderr)
        process, result = self.cli("license", "MIT", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["license"], "MIT")
        self.assertIn(str(self.root / "LICENSE"), result["created"])
        self.assertIn(str(self.root / "quickly.json"), result["modified"])
        self.assertIn(str(self.root / "pyproject.toml"), result["modified"])

    def test_design_keeps_launcher_output_out_of_json(self):
        self.create()
        executable = self.parent / "cambalache"
        executable.write_text("#!/bin/sh\necho launcher-output\n")
        executable.chmod(0o755)
        env = dict(self.env, PATH=str(self.parent) + os.pathsep + self.env.get("PATH", ""))
        process, result = self.cli("design", "--json", cwd=self.root, env=env)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertIsNone(result["data"]["project_file"])
        self.assertIsInstance(result["data"]["process_id"], int)
        self.assertTrue(result["next_steps"])
        self.assertIn("launcher-output", process.stderr)

    def test_keyboard_interrupt_returns_json_error(self):
        import io
        from unittest import mock
        from quickly.cli import main

        with mock.patch("quickly.cli.build_parser") as build_parser:
            parser = mock.Mock()
            args = mock.Mock()
            args.version = False
            args.about = False
            args.func = mock.Mock(side_effect=KeyboardInterrupt)
            args.json = True
            parser.parse_args.return_value = args
            build_parser.return_value = parser
            output = io.StringIO()
            with mock.patch("sys.argv", ["quickly", "--json", "run"]):
                with mock.patch("sys.stdout", output):
                    code = main(["--json", "run"])
        self.assertEqual(code, 130)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["message"], "Interrupted.")
        self.assertEqual(result["created"], [])
        self.assertEqual(result["modified"], [])
        self.assertEqual(result["next_steps"], [])
        self.assertEqual(result["data"], {})

    def test_command_errors_return_structured_json(self):
        self.create()
        process, result = self.cli("save", "msg", "--json", cwd=self.root)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("Git repository", result["message"])

        process, result = self.cli("i18n", "compile", "--json", cwd=self.parent)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("no quickly.json", result["message"])

        (self.root / "po" / "LINGUAS").write_text("en\n")
        (self.root / "po" / "en.po").write_text("")
        env = dict(self.env, PATH="/nonexistent")
        process, result = self.cli("i18n", "compile", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("msgfmt not found", result["message"])

    def test_release_and_share_json_require_confirmation(self):
        process, result = self.cli("release", "--json")
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("--dry-run or --yes", result["message"])

        process, result = self.cli("share", "ppa", "--json")
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("--dry-run or --yes", result["message"])

    def test_package_missing_tool_returns_structured_json(self):
        self.create()
        env = dict(self.env, PATH="/nonexistent")
        process, result = self.cli("package", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("dpkg-deb not found", result["message"])

    def test_package_invalid_metadata_returns_json_error(self):
        self.create()
        (self.root / "pyproject.toml").write_text("[project]\nname = \"my-app\"\n", encoding="utf-8")
        fake_dpkg = self.parent / "dpkg-deb"
        fake_dpkg.write_text("#!/bin/sh\nexit 0\n")
        fake_dpkg.chmod(0o755)
        env = dict(self.env, PATH=str(self.parent) + os.pathsep + self.env.get("PATH", ""))
        process, result = self.cli("package", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(result["status"], "error")
        self.assertTrue(result["message"])

    def test_package_invalid_entry_point_returns_json_error(self):
        self.create()
        pyproject = self.root / "pyproject.toml"
        text = pyproject.read_text(encoding="utf-8")
        pyproject.write_text(text.replace('my_app.app:main', 'bad entry point'), encoding="utf-8")
        bindir = self.parent / "binpkg"
        bindir.mkdir(exist_ok=True)
        (bindir / "dpkg-deb").write_text("#!/bin/sh\nexit 0\n")
        (bindir / "dpkg-deb").chmod(0o755)
        env = dict(self.env, PATH=str(bindir) + os.pathsep + self.env.get("PATH", ""))
        process, result = self.cli("package", "--maintainer", "Test <t@example.com>", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(result["status"], "error")
        self.assertIn("entry point", result["message"].lower())

    def test_package_missing_license_file_returns_json_error(self):
        self.create()
        meta = json.loads((self.root / "quickly.json").read_text(encoding="utf-8"))
        meta["license"] = "MIT"
        (self.root / "quickly.json").write_text(json.dumps(meta), encoding="utf-8")
        bindir = self.parent / "binpkg3"
        bindir.mkdir(exist_ok=True)
        (bindir / "dpkg-deb").write_text("#!/bin/sh\nexit 0\n")
        (bindir / "dpkg-deb").chmod(0o755)
        env = dict(self.env, PATH=str(bindir) + os.pathsep + self.env.get("PATH", ""))
        process, result = self.cli("package", "--maintainer", "Test <t@example.com>", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(result["status"], "error")
        self.assertIn("LICENSE file", result["message"])

    def test_package_invalid_config_fields_return_json_error(self):
        self.create()
        bindir = self.parent / "binpkg2"
        bindir.mkdir(exist_ok=True)
        (bindir / "dpkg-deb").write_text("#!/bin/sh\nexit 0\n")
        (bindir / "dpkg-deb").chmod(0o755)
        env = dict(self.env, PATH=str(bindir) + os.pathsep + self.env.get("PATH", ""))
        original = (self.root / "pyproject.toml").read_text(encoding="utf-8")
        if 'maintainer =' not in original:
            original = original.replace(
                '[tool.quickly.debian]', '[tool.quickly.debian]\nmaintainer = "Test <t@example.com>"', 1
            )
        cases = [
            ('version = "0.1.0"', 'version = "???"', "version"),
            ('maintainer = "Test <t@example.com>"', 'maintainer = "not-an-email"', "maintainer"),
            ('desktop-file = "my-app.desktop"', 'desktop-file = "../bad.desktop"', "desktop-file"),
            ('changelog = "CHANGELOG.md"', 'changelog = "missing.md"', "changelog"),
            ('section = "utils"', 'section = "Bad Section"', "section"),
            ('priority = "optional"', 'priority = "Bad"', "priority"),
            ('architecture = "all"', 'architecture = "??"', "architecture"),
            ('distribution = "unstable"', 'distribution = "Bad Dist"', "distribution"),
            ('depends = ["python3 (>= 3.10)", "python3-gi", "gir1.2-gtk-4.0"]', 'depends = "nope"', "depends"),
            ('source-exclude = [".env", ".env.*"]', 'source-exclude = "nope"', "source-exclude"),
        ]
        for old_text, new_text, expected in cases:
            with self.subTest(expected=expected):
                (self.root / "pyproject.toml").write_text(original.replace(old_text, new_text, 1), encoding="utf-8")
                process, result = self.cli("package", "--json", cwd=self.root, env=env)
                self.assertNotEqual(process.returncode, 0)
                self.assertEqual(result["status"], "error")
                self.assertIn(expected, result["message"].lower())

    def test_edit_without_editor_returns_structured_json(self):
        self.create()
        env = dict(self.env)
        env.pop("EDITOR", None)
        process, result = self.cli("edit", "--json", cwd=self.root, env=env)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("EDITOR is not set", result["message"])

    def test_run_success_json_payload(self):
        self.create()
        (self.root / "src" / "my_app" / "__main__.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
        process, result = self.cli("run", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["application_exit_code"], 0)
        self.assertEqual(result["message"], "")
        self.assertEqual(result["created"], [])

    def test_edit_missing_executable_returns_json_error(self):
        self.create()
        process, result = self.cli("edit", "--json", cwd=self.root, env=dict(self.env, EDITOR="definitely-not-an-editor-xyz"))
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(result["status"], "error")
        self.assertIn("was not found", result["message"])

    def test_invalid_share_target_returns_structured_json(self):
        process, result = self.cli("share", "bad-target", "--dry-run", "--json", cwd=self.parent)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("select a publishing target", result["message"])

    def test_new_and_add_json_payloads(self):
        process, result = self.cli("new", "ubuntu-application", "my-app", "--no-git", "--json")
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["created"], [str(self.root)])
        self.assertEqual(result["modified"], [])
        self.assertEqual(result["data"], {})
        self.assertIsInstance(result["message"], str)
        self.assertTrue(any("quickly run" in step for step in result["next_steps"]))

        process, result = self.cli("add", "window", "settings", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["created"]), 2)
        self.assertTrue(all(path.startswith(str(self.root)) for path in result["created"]))
        self.assertTrue(result["next_steps"])

    def test_i18n_compile_json_payload(self):
        self.create()
        (self.root / "po" / "LINGUAS").write_text("en\n")
        (self.root / "po" / "en.po").write_text("")
        bindir = self.parent / "binmsg"
        bindir.mkdir(exist_ok=True)
        msgfmt = bindir / "msgfmt"
        msgfmt.write_text("#!/bin/sh\nout=''\nwhile [ $# -gt 0 ]; do if [ \"$1\" = '-o' ]; then out=\"$2\"; shift 2; else shift; fi; done\ntouch \"$out\"\nexit 0\n")
        msgfmt.chmod(0o755)
        env = dict(self.env, PATH=str(bindir) + os.pathsep + self.env.get("PATH", ""))
        process, result = self.cli("i18n", "compile", "--dry-run", "--json", cwd=self.root, env=env)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["created"], [])
        self.assertEqual(result["data"]["domain"], "my_app")
        self.assertEqual(result["data"]["languages"], ["en"])
        self.assertTrue(result["data"]["dry_run"])
        self.assertEqual(len(result["data"]["compiled"]), 1)

        process, result = self.cli("i18n", "compile", "--json", cwd=self.root, env=env)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["created"]), 1)
        self.assertEqual(result["data"]["dry_run"], False)
        self.assertTrue(Path(result["created"][0]).is_file())

    @unittest.skipUnless(shutil.which("git") and shutil.which("dpkg-deb"), "git and dpkg-deb required")
    def test_package_and_release_preview(self):
        self.create()
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, capture_output=True)
        git("init", "-q")
        git("config", "user.name", "Example Developer")
        git("config", "user.email", "dev@example.com")
        git("config", "commit.gpgsign", "false")
        git("config", "tag.gpgsign", "false")
        git("add", ".")
        git("commit", "-qm", "Initial")
        process, result = self.cli("release", "--json", cwd=self.root)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("--yes", result["message"])
        process, result = self.cli("release", "--dry-run", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0)
        self.assertFalse(result["created"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["version"], "0.1.0")
        self.assertEqual(result["data"]["tag"], "v0.1.0")
        self.assertIsInstance(result["data"]["commit"], str)
        self.assertEqual(len(result["data"]["planned_outputs"]), 2)
        process, result = self.cli("release", "--yes", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["data"]["tag"], "v0.1.0")
        self.assertEqual(len(result["created"]), 2)
        self.assertTrue(all(Path(path).is_file() for path in result["created"]))
        process, result = self.cli("package", "--source", "--json", cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(result["created"]), 2)
        self.assertTrue(all(Path(path).is_file() for path in result["created"]))
