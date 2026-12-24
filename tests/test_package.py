# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from quickly.commands.new import create_project
from quickly.commands.package import build_control, build_deb, deb_name, read_pyproject
from quickly.errors import QuicklyError
from quickly.project import load_project


class ControlTest(unittest.TestCase):
    def test_deb_name_has_no_underscore(self):
        self.assertEqual(deb_name("my_app"), "my-app")

    def test_control_fields(self):
        text = build_control("my_app", "1.2.3", "My App", "A <a@b.c>")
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
        self.assertEqual(read_pyproject(self.root), ("0.1.0", "My App"))

    def test_missing_version(self):
        (self.root / "pyproject.toml").write_text("[project]\nname = 'x'\n")
        with self.assertRaises(QuicklyError):
            read_pyproject(self.root)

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


if __name__ == "__main__":
    unittest.main()
