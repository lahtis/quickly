# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly package: build an installable .deb package of the project."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..errors import QuicklyError
from ..project import find_project_root, load_project

# Packages the generated app needs at run time (Ubuntu names).
DEPENDS = "python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0"

LAUNCHER = """#!/usr/bin/python3
import sys

from {pkg}.app import main

sys.exit(main())
"""


def register(subparsers):
    parser = subparsers.add_parser("package", help="build a .deb package of the project")
    parser.add_argument(
        "--maintainer",
        help="maintainer as 'Name <email>' (default: from git config)",
    )
    parser.set_defaults(func=run)


def read_pyproject(root):
    """Return (version, description) from the project's pyproject.toml."""
    path = root / "pyproject.toml"
    if not path.is_file():
        raise QuicklyError(f"{path} not found")
    text = path.read_text(encoding="utf-8")
    # Look only inside the [project] table.
    section = re.search(r"^\[project\]\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
    body = section.group(1) if section else ""
    version = re.search(r'^version\s*=\s*"([^"]+)"', body, re.M)
    description = re.search(r'^description\s*=\s*"([^"]*)"', body, re.M)
    if not version:
        raise QuicklyError("no version found in the [project] table of pyproject.toml")
    return version.group(1), (description.group(1) if description else "")


def deb_name(name):
    """Debian package names may not contain underscores."""
    return name.replace("_", "-")


def git_maintainer(root):
    def git(key):
        result = subprocess.run(
            ["git", "config", key], cwd=root, capture_output=True, text=True, check=False
        )
        return result.stdout.strip() if result.returncode == 0 else ""

    if shutil.which("git"):
        name, email = git("user.name"), git("user.email")
        if name and email:
            return f"{name} <{email}>"
    return "Unknown <unknown@localhost>"


def build_control(name, version, description, maintainer):
    return (
        f"Package: {deb_name(name)}\n"
        f"Version: {version}\n"
        "Section: utils\n"
        "Priority: optional\n"
        "Architecture: all\n"
        f"Depends: {DEPENDS}\n"
        f"Maintainer: {maintainer}\n"
        f"Description: {description or name}\n"
    )


def fix_permissions(tree):
    """dpkg-deb wants directories 0755; files 0644 (the launcher is set separately)."""
    for path in [tree, *tree.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)


def stage(root, project, staging, control):
    """Lay out the files as they will appear on the target system."""
    pkg = project["pkg"]
    source = root / pkg
    if not source.is_dir():
        raise QuicklyError(f"package directory '{pkg}' not found in {root}")

    shutil.copytree(
        source,
        staging / "usr" / "lib" / "python3" / "dist-packages" / pkg,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    desktop = root / f"{project['name']}.desktop"
    if desktop.is_file():
        target = staging / "usr" / "share" / "applications"
        target.mkdir(parents=True)
        shutil.copyfile(desktop, target / desktop.name)

    (staging / "DEBIAN").mkdir()
    (staging / "DEBIAN" / "control").write_text(control, encoding="utf-8")

    fix_permissions(staging)

    launcher = staging / "usr" / "bin" / project["name"]
    launcher.parent.mkdir(parents=True)
    launcher.write_text(LAUNCHER.format(pkg=pkg), encoding="utf-8")
    launcher.parent.chmod(0o755)
    launcher.chmod(0o755)


def build_deb(root, project, maintainer=None):
    """Build the .deb into <root>/dist and return its path."""
    if not shutil.which("dpkg-deb"):
        raise QuicklyError("dpkg-deb not found. This command needs Debian or Ubuntu.")

    version, description = read_pyproject(root)
    control = build_control(
        project["name"], version, description, maintainer or git_maintainer(root)
    )

    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    output = dist / f"{deb_name(project['name'])}_{version}_all.deb"

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "pkgroot"
        staging.mkdir()
        stage(root, project, staging, control)
        result = subprocess.run(
            ["dpkg-deb", "--build", "--root-owner-group", str(staging), str(output)],
            capture_output=True,
            text=True,
            check=False,
        )
    if result.returncode != 0:
        raise QuicklyError(f"dpkg-deb failed:\n{result.stderr.strip()}")
    return output


def run(args):
    root = find_project_root()
    project = load_project(root)
    output = build_deb(root, project, args.maintainer)
    print(f"Built {output.relative_to(root)}")
    print("Install with:")
    print(f"  sudo apt install ./{output.relative_to(root)}")
    return 0
