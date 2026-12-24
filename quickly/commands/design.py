# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly design: open the project's user interface in Cambalache."""

import shutil
import subprocess

from ..errors import QuicklyError
from ..project import find_project_root, load_project

FLATPAK_ID = "ar.xjuan.Cambalache"

INSTALL_HINT = (
    "Cambalache was not found. Install it with:\n"
    "  flatpak install flathub ar.xjuan.Cambalache"
)


def register(subparsers):
    parser = subparsers.add_parser("design", help="edit the user interface in Cambalache")
    parser.set_defaults(func=run)


def find_cambalache():
    """Return the command that starts Cambalache, or raise if it is not installed."""
    if shutil.which("cambalache"):
        return ["cambalache"]
    if shutil.which("flatpak"):
        result = subprocess.run(
            ["flatpak", "info", FLATPAK_ID],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            return ["flatpak", "run", FLATPAK_ID]
    raise QuicklyError(INSTALL_HINT)


def find_cambalache_project(root):
    """Return the nearest *.cmb file, ordered by path, or None."""
    files = sorted(
        (path for path in root.rglob("*.cmb") if path.is_file()),
        key=lambda path: (len(path.relative_to(root).parts), path.relative_to(root).as_posix()),
    )
    return files[0] if files else None


def build_command(launcher, cmb_file):
    return [*launcher, str(cmb_file)] if cmb_file else list(launcher)


def run(args):
    root = find_project_root()
    project = load_project(root)
    launcher = find_cambalache()
    cmb_file = find_cambalache_project(root)

    if cmb_file is None:
        ui_file = root / project["pkg"] / "ui" / "main.ui"
        print("No Cambalache project (*.cmb) in this project yet.")
        print("In Cambalache choose New Project, save it in this directory, and add")
        print(f"the existing file: {ui_file.relative_to(root)}")

    # Start Cambalache in the background so the terminal stays free.
    subprocess.Popen(build_command(launcher, cmb_file), cwd=root, start_new_session=True)
    return 0
