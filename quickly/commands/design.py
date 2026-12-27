# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly design: open the project's user interface in Cambalache."""

import shutil
import subprocess
import sys

from ..errors import QuicklyError
from ..project import find_project_root, load_project, package_dir
from ..render import make_variables
from ..results import complete, json_enabled
from ..templates import discover_templates, resolve_template, template_defaults

FLATPAK_ID = "ar.xjuan.Cambalache"

INSTALL_HINT = (
    "Cambalache was not found. Install it with your package manager or with Flatpak:\n"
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
        try:
            result = subprocess.run(
                ["flatpak", "info", FLATPAK_ID],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass
        else:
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


def find_main_ui(root, project):
    """Find the template's UI file, including layouts outside the package root."""
    expected = package_dir(root, project) / "ui" / "main.ui"
    if expected.is_file():
        return expected
    files = sorted(
        (path for path in root.rglob("main.ui") if path.is_file()),
        key=lambda path: (len(path.relative_to(root).parts), path.relative_to(root).as_posix()),
    )
    return files[0] if files else None


def check_interface(root, project):
    """Stop early when the template has no user interface and none has been added."""
    template = project.get("template")
    if template not in discover_templates():
        return
    defaults = template_defaults(resolve_template(template)[1], make_variables(project["name"]))
    if not defaults["interface"] and not any(root.rglob("*.ui")):
        raise QuicklyError(f"this '{template}' project has no user interface to design. "
                           "Use 'quickly edit' to change the source code.")


def build_command(launcher, cmb_file):
    return [*launcher, str(cmb_file)] if cmb_file else list(launcher)


def run(args):
    root = find_project_root()
    project = load_project(root)
    cmb_file = find_cambalache_project(root)
    if cmb_file is None:
        check_interface(root, project)
    launcher = find_cambalache()

    if cmb_file is None:
        ui_file = find_main_ui(root, project)
        print("No Cambalache project (*.cmb) in this project yet.")
        print("In Cambalache choose New Project and save it in this directory.")
        if ui_file:
            print(f"Add the existing file: {ui_file.relative_to(root)}")
        else:
            print("Add your project's existing GTK UI file to the new project.")

    # Start Cambalache in the background so the terminal stays free.
    try:
        options = {"stdout": sys.stderr} if json_enabled(args) else {}
        process = subprocess.Popen(build_command(launcher, cmb_file), cwd=root, start_new_session=True, **options)
    except OSError as error:
        raise QuicklyError(f"could not start Cambalache: {error}") from error
    status = process.poll()
    if status:
        raise QuicklyError(f"Cambalache exited with status {status}")
    return complete(args, data={"project_file": str(cmb_file) if cmb_file else None,
                                "process_id": process.pid},
                    next_steps=[] if cmb_file else ["Create a Cambalache project in the project directory."])
