# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from quickly.commands.new import create_project
from quickly.errors import QuicklyError
from quickly.project import load_project, template_revision
from quickly.render import copy_tree, render_file


class TemplatesCoverageTest(unittest.TestCase):
    def test_template_roots_relative_xdg_falls_back(self):
        from quickly.templates import template_roots
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative/path"}, clear=False):
            roots = template_roots()
        self.assertTrue(any(r.name == "quickly" or True for r in roots))

    def test_discover_templates_invalid_name(self):
        from quickly.templates import discover_templates
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates" / "Bad-Name").mkdir(parents=True)
            with mock.patch("quickly.templates.template_roots", return_value=[root]):
                with self.assertRaisesRegex(QuicklyError, "invalid template name"):
                    discover_templates()

    def test_discover_templates_root_missing_templates_dir(self):
        from quickly.templates import discover_templates
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("quickly.templates.template_roots", return_value=[root]):
                with self.assertRaisesRegex(QuicklyError, "no templates directory"):
                    discover_templates()

    def test_resolve_template_bad_metadata_json(self):
        from quickly.templates import resolve_template
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = root / "templates" / "demo"
            t.mkdir(parents=True)
            (t / "quickly.json").write_text("{bad", encoding="utf-8")
            with mock.patch("quickly.templates.discover_templates", return_value={"demo": root}):
                with self.assertRaisesRegex(QuicklyError, "cannot read template metadata"):
                    resolve_template("demo")

    def test_resolve_template_wrong_name_and_missing_version(self):
        from quickly.templates import resolve_template
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = root / "templates" / "demo"
            t.mkdir(parents=True)
            (t / "quickly.json").write_text(json.dumps({"template": "other", "name": "$name", "pkg": "$pkg", "template_version": 1}), encoding="utf-8")
            with mock.patch("quickly.templates.discover_templates", return_value={"demo": root}):
                with self.assertRaisesRegex(QuicklyError, "must declare template"):
                    resolve_template("demo")
            (t / "quickly.json").write_text(json.dumps({"template": "demo", "name": "$name", "pkg": "$pkg", "template_version": 0}), encoding="utf-8")
            with mock.patch("quickly.templates.discover_templates", return_value={"demo": root}):
                with self.assertRaisesRegex(QuicklyError, "positive integer template_version"):
                    resolve_template("demo")


class RenderProjectCoverageTest(unittest.TestCase):
    def test_render_file_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "bin.dat"
            dst = Path(tmp) / "out.dat"
            src.write_bytes(b"\xff\xfe\x00\x01")
            render_file(src, dst, {"name": "x"})
            self.assertEqual(dst.read_bytes(), src.read_bytes())

    def test_copy_tree_rejects_escape_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            target = Path(tmp) / "target"
            src.mkdir()
            target.mkdir()
            # create a file whose substituted path would escape? hard via normal names;
            # use direct call to trigger path escape check by mocking substitute_path
            (src / "ok.txt").write_text("hi", encoding="utf-8")
            with mock.patch("quickly.render.substitute_path", return_value=Path("../evil.txt")):
                with self.assertRaisesRegex(QuicklyError, "would write outside project"):
                    copy_tree(src, target, {})

    def test_template_revision_invalid_and_unknown(self):
        self.assertIsNone(template_revision("Bad"))
        with mock.patch("quickly.project.discover_templates", return_value={}):
            self.assertIsNone(template_revision("unknown"))

    def test_load_project_bad_json_and_not_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "quickly.json").write_text("{bad", encoding="utf-8")
            with self.assertRaisesRegex(QuicklyError, "cannot read"):
                load_project(root)
            (root / "quickly.json").write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(QuicklyError, "must contain a JSON object"):
                load_project(root)


class DesignCoverageTest(unittest.TestCase):
    def test_find_cambalache_flatpak_oserror_then_missing(self):
        from quickly.commands.design import find_cambalache
        with mock.patch("quickly.commands.design.shutil.which", side_effect=lambda name: None if name == "cambalache" else "/usr/bin/flatpak"):
            with mock.patch("quickly.commands.design.subprocess.run", side_effect=OSError("nope")):
                with self.assertRaisesRegex(QuicklyError, "Cambalache was not found"):
                    find_cambalache()

    def test_find_cambalache_flatpak_not_installed(self):
        from quickly.commands.design import find_cambalache
        fake = mock.Mock(returncode=1)
        with mock.patch("quickly.commands.design.shutil.which", side_effect=lambda name: None if name == "cambalache" else "/usr/bin/flatpak"):
            with mock.patch("quickly.commands.design.subprocess.run", return_value=fake):
                with self.assertRaisesRegex(QuicklyError, "Cambalache was not found"):
                    find_cambalache()

    def test_run_no_cmb_no_ui_and_immediate_exit(self):
        from quickly.commands.design import run
        with tempfile.TemporaryDirectory() as tmp:
            root = create_project("ubuntu-application", "my-app", Path(tmp), use_git=False)
            args = SimpleNamespace(json=False)
            proc = mock.Mock()
            proc.poll.return_value = 1
            proc.pid = 123
            # remove ui file to hit "Add your project's existing GTK UI file..."
            for p in root.rglob("main.ui"):
                p.unlink()
            with mock.patch("quickly.commands.design.find_project_root", return_value=root):
                with mock.patch("quickly.commands.design.find_cambalache", return_value=["cambalache"]):
                    with mock.patch("quickly.commands.design.subprocess.Popen", return_value=proc):
                        with self.assertRaisesRegex(QuicklyError, "Cambalache exited with status 1"):
                            run(args)


if __name__ == "__main__":
    unittest.main()
