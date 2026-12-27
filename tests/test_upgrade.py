# SPDX-License-Identifier: GPL-3.0-or-later
"""Upgrade projects made from every recorded template version."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quickly import upgrade_core
from quickly.cli import main
from quickly.commands.new import create_project
from quickly.commands.upgrade import plan_upgrade
from quickly.errors import QuicklyError
from quickly.project import load_project
from quickly.template_history import load_versions
from quickly.templates import resolve_template

TEMPLATE = "ubuntu-application"
OLD_VERSIONS = [version for version in load_versions(TEMPLATE)
                if version[0] < resolve_template(TEMPLATE)[1]["template_version"]]
WINDOW = "src/my_app/window.py"
# The template later changed this line too.
CONFLICTING_EDIT = ('self.set_child(builder.get_object("content"))', 'self.set_child(MyBox(builder.get_object("content")))')


class UpgradeTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()

    def old_project(self, version=OLD_VERSIONS[1], license_identifier=None, **metadata):
        """Create a project as it was when the given template version was current."""
        revision, files = version
        root = create_project(TEMPLATE, "my-app", self.tmp / f"p{len(list(self.tmp.iterdir()))}", use_git=False,
                              license_identifier=license_identifier, **metadata)
        project = {**load_project(root), "template_version": revision}
        variables = upgrade_core.project_variables(root, project, resolve_template(TEMPLATE)[1])
        shutil.rmtree(root / "src")
        shutil.rmtree(root / "po")
        for name, content in upgrade_core.render(files, project, variables).items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(upgrade_core.with_notice(name, content, license_identifier))
        (root / "quickly.json").write_text(json.dumps(project, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return root

    def plan(self, root):
        return plan_upgrade(root, load_project(root))

    def actions(self, root):
        return {change.path: change.action for change in self.plan(root).changes}

    def edit(self, root, name, old, new):
        text = (root / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (root / name).write_text(text.replace(old, new, 1), encoding="utf-8")

    def quickly(self, root, *arguments):
        cwd = os.getcwd()
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as output, \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                code = main(["upgrade", *arguments])
        finally:
            os.chdir(cwd)
        return code, output.getvalue(), errors.getvalue()

    @staticmethod
    def snapshot(root):
        return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*")
                if path.is_file() and ".git" not in path.parts}


class PlanTest(UpgradeTestCase):
    def test_unchanged_projects_become_the_current_template(self):
        for number, version in enumerate(OLD_VERSIONS):
            for options in ({}, {"license_identifier": "MIT", "author": "Me", "description": 'My "own" <app>'}):
                with self.subTest(number=number, revision=version[0], **options):
                    root = self.old_project(version, **options)
                    plan = self.plan(root)
                    self.assertEqual(plan.select("merge", "conflict", "deleted", "exists"), [])
                    result = {**self.snapshot(root), **{change.path: change.content for change in plan.writes}}
                    fresh = self.snapshot(create_project(TEMPLATE, "my-app", self.tmp / f"f{number}{len(options)}",
                                                         use_git=False, **options))
                    self.assertEqual(result, fresh)

    def test_current_project_needs_nothing(self):
        for template in (TEMPLATE, "ubuntu-cli", "python-library"):
            root = create_project(template, "my-app", self.tmp / template, use_git=False)
            self.assertEqual(self.plan(root).changes, [])
            self.assertIn("already uses the latest", self.quickly(root, "--dry-run")[1])

    def test_separate_changes_are_merged(self):
        root = self.old_project()
        self.edit(root, WINDOW, "class ", "MY_SETTING = 1\n\n\nclass ")
        window = next(change for change in self.plan(root).changes if change.path == WINDOW)
        self.assertEqual(window.action, "merge")
        self.assertIn(b"MY_SETTING = 1", window.content)
        self.assertIn(b"isinstance(content, Gtk.Widget)", window.content)

    def test_overlapping_and_broken_merges_are_conflicts(self):
        root = self.old_project()
        self.edit(root, WINDOW, *CONFLICTING_EDIT)
        self.assertEqual(self.actions(root)[WINDOW], "conflict")
        with mock.patch.object(upgrade_core, "merge", return_value=(b"def broken(:\n", False)):
            window = next(change for change in self.plan(root).changes if change.path == WINDOW)
        self.assertEqual(window.action, "conflict")
        self.assertIn("not valid", window.reason)
        for name in ("a.ui", "a.json", "a.toml"):
            self.assertTrue(upgrade_core.problem_in(name, b"<{"), name)

    def test_deleted_added_and_protected_files(self):
        root = self.old_project(OLD_VERSIONS[0])  # Revision 3 has no About dialog or translations.
        (root / "src/my_app/about.py").write_text("mine = True\n")
        (root / WINDOW).unlink()
        (root / "po").mkdir()
        (root / "po/LINGUAS").write_text("fi\n")
        (root / "CHANGELOG.md").write_text("my notes\n")
        (root / "LICENSE").write_text("my terms\n")
        actions = self.actions(root)
        self.assertEqual(actions["src/my_app/about.py"], "exists")
        self.assertEqual(actions[WINDOW], "deleted")
        self.assertEqual(actions["src/my_app/i18n.py"], "add")
        for name in ("po/LINGUAS", "CHANGELOG.md", "LICENSE"):
            self.assertNotIn(name, actions)

    def test_owner_values_are_kept(self):
        root = self.old_project()
        self.edit(root, "pyproject.toml", 'version = "0.1.0"', 'version = "2.5.0"')
        self.edit(root, "pyproject.toml", "dependencies = []", 'dependencies = ["requests"]')
        (root / "src/my_app/extra.py").write_text("mine = True\n")
        plan = self.plan(root)
        for change in plan.writes:
            if change.path == "pyproject.toml":
                self.assertIn(b'version = "2.5.0"', change.content)
                self.assertIn(b'"requests"', change.content)
        self.assertNotIn("src/my_app/extra.py", {change.path for change in plan.changes})

    def test_year_of_an_older_project_is_kept(self):
        root = self.old_project(OLD_VERSIONS[3])  # An early version with a copyright notice.
        about = root / "src/my_app/about.py"
        year = upgrade_core.creation_year(root, load_project(root))
        about.write_text(about.read_text(encoding="utf-8").replace(f"© {year}", "© 2020"), encoding="utf-8")
        content = {change.path: (change.action, change.content) for change in self.plan(root).writes}
        self.assertEqual(content["src/my_app/about.py"][0], "update")
        self.assertIn("© 2020".encode(), content["src/my_app/about.py"][1])

    def test_unsupported_projects_are_explained(self):
        root = self.old_project()
        project = load_project(root)
        for changes, message in (
            ({"template_version": 2}, "too old"), ({"template_version": None}, "too old"),
            ({"template": "other"}, "own templates"), ({"pkg": "missing"}, "not found"),
        ):
            with self.subTest(changes), self.assertRaisesRegex(QuicklyError, message):
                plan_upgrade(root, {**project, **changes})
        outside = self.tmp / "outside.py"
        outside.write_text("secret")
        (root / WINDOW).unlink()
        (root / WINDOW).symlink_to(outside)
        with self.assertRaisesRegex(QuicklyError, "symbolic link"):
            self.plan(root)


class CommandTest(UpgradeTestCase):
    def test_dry_run_shows_changes_and_writes_nothing(self):
        root = self.old_project()
        self.edit(root, WINDOW, "class ", "MY_SETTING = 1\n\n\nclass ")
        before = self.snapshot(root)
        code, output, _ = self.quickly(root, "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn(f"from revision 4 to {resolve_template(TEMPLATE)[1]['template_version']}", output)
        self.assertIn(f"Merge    {WINDOW}  (keeps your changes)", output)
        self.assertNotIn("+++", output)
        output = self.quickly(root, "--dry-run", "--diff")[1]
        self.assertIn(f"+++ b/{WINDOW}", output)
        self.assertNotIn("-MY_SETTING", output)
        data = json.loads(self.quickly(root, "--dry-run", "--diff", "--json")[1])["data"]
        self.assertEqual((data["old_revision"], data["new_revision"], data["dry_run"]), (4, resolve_template(TEMPLATE)[1]["template_version"], True))
        self.assertTrue(all("diff" in change for change in data["changes"]))
        self.assertEqual(self.snapshot(root), before)

    def git_project(self, *arguments, **options):
        root = self.old_project(*arguments, **options)
        self.git(root, "init", "-q")
        self.save(root)
        return root

    def git(self, root, *arguments):
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=t@example.com", *arguments],
                              cwd=root, check=True, capture_output=True, text=True).stdout

    def save(self, root):
        self.git(root, "add", "-A")
        self.git(root, "commit", "-qm", "Save")

    def test_every_version_upgrades_once_without_a_commit(self):
        for number, version in enumerate(OLD_VERSIONS):
            with self.subTest(number=number, revision=version[0]):
                root = self.git_project(version)
                self.edit(root, "README.md", "## Layout", "My notes.\n\n## Layout")
                self.save(root)
                head = self.git(root, "rev-parse", "HEAD")
                code, output, errors = self.quickly(root, "--yes")
                self.assertEqual((code, errors), (0, ""), output)
                self.assertIn("My notes.", (root / "README.md").read_text())
                self.assertEqual(self.git(root, "rev-parse", "HEAD"), head)
                for path in root.rglob("*.py"):
                    compile(path.read_text(encoding="utf-8"), str(path), "exec")
                after = self.snapshot(root)
                self.assertIn("already uses the latest", self.quickly(root, "--yes")[1])
                self.assertEqual(self.snapshot(root), after)

    def test_question_and_undo(self):
        root = self.git_project()
        before = self.snapshot(root)
        with mock.patch("builtins.input", return_value=""):
            code, output, _ = self.quickly(root)
        self.assertEqual((code, self.snapshot(root)), (0, before))
        self.assertIn("cancelled", output)
        with mock.patch("builtins.input", side_effect=EOFError):
            self.assertIn("use --yes", self.quickly(root)[2])
        self.assertIn("use --yes", self.quickly(root, "--json")[1])
        self.assertEqual(self.snapshot(root), before)
        with mock.patch("builtins.input", return_value="y"):
            self.assertIn("git stash -u", self.quickly(root)[1])
        self.assertNotEqual(self.snapshot(root), before)
        self.git(root, "stash", "-u")
        self.assertEqual(self.snapshot(root), before)

    def test_unsaved_changes_stop_the_upgrade(self):
        root = self.old_project()
        self.assertIn("no Git repository", self.quickly(root, "--yes")[2])
        self.git(root, "init", "-q")
        self.assertIn("save your changes first", self.quickly(root, "--yes")[2])
        self.save(root)
        (root / "new.txt").write_text("unsaved")
        before = self.snapshot(root)
        code, _, errors = self.quickly(root, "--yes")
        self.assertEqual(code, 1)
        self.assertIn('quickly save "Before upgrade"', errors)
        self.assertEqual(self.snapshot(root), before)

    def test_conflicts_are_written_only_on_request(self):
        root = self.git_project()
        self.edit(root, WINDOW, *CONFLICTING_EDIT)
        self.save(root)
        before = self.snapshot(root)
        self.assertEqual(self.quickly(root, "--dry-run")[0], 0)
        code, output, _ = self.quickly(root, "--yes")
        self.assertEqual((code, self.snapshot(root)), (1, before))
        self.assertIn("Nothing was changed", output)
        code, output, _ = self.quickly(root, "--yes", "--merge", "--json")
        result = json.loads(output)
        self.assertEqual((code, result["next_steps"][0]), (1, f"Resolve the conflict in {WINDOW}"))
        self.assertIn(str(root / WINDOW), result["modified"])
        text = (root / WINDOW).read_text(encoding="utf-8")
        for expected in ("<<<<<<< your version", "MyBox(", ">>>>>>> new template"):
            self.assertIn(expected, text)

    def test_failed_upgrade_is_rolled_back(self):
        root = self.git_project(OLD_VERSIONS[0])
        before = self.snapshot(root)
        directories = {path for path in root.rglob("*") if path.is_dir() and ".git" not in path.parts}
        write_bytes = Path.write_bytes
        for error in (OSError("disk full"), KeyboardInterrupt()):
            for fail_at in (1, 5, 10):
                calls = []

                def failing(path, content):
                    calls.append(path)
                    if len(calls) == fail_at:
                        write_bytes(path, content[:3])
                        raise error
                    return write_bytes(path, content)

                plan = self.plan(root)
                self.assertGreaterEqual(len(plan.writes), 10)
                with self.subTest(error=error, fail_at=fail_at), \
                     mock.patch.object(Path, "write_bytes", autospec=True, side_effect=failing), \
                     self.assertRaises(type(error)):
                    upgrade_core.apply_upgrade(plan)
                self.assertEqual(self.snapshot(root), before)
                self.assertEqual({path for path in root.rglob("*") if path.is_dir() and ".git" not in path.parts},
                                 directories)

    def test_file_edited_after_planning_is_kept(self):
        root = self.git_project()
        plan = self.plan(root)
        self.edit(root, WINDOW, "class ", "NEW = 1\n\n\nclass ")
        before = self.snapshot(root)
        with self.assertRaisesRegex(QuicklyError, "changed after"):
            upgrade_core.apply_upgrade(plan)
        self.assertEqual(self.snapshot(root), before)


if __name__ == "__main__":
    unittest.main()
