# SPDX-License-Identifier: GPL-3.0-or-later
"""Open project source files in the configured editor."""

import os
import shlex
import shutil
import subprocess
from pathlib import Path

from ..errors import QuicklyError
from ..project import find_project_root

SOURCE_SUFFIXES = {".py", ".ui"}
EXCLUDED_DIRECTORIES = {"__pycache__", "build", "dist", "venv"}


def register(subparsers):
    parser = subparsers.add_parser("edit", help="open project source files in EDITOR")
    parser.set_defaults(func=run)


def editor_command(value):
    """Parse EDITOR into an executable and arguments without invoking a shell."""
    if not value or not value.strip():
        raise QuicklyError("EDITOR is not set. Set it to an editor command, e.g. EDITOR=nano")
    try:
        command = shlex.split(value)
    except ValueError as error:
        raise QuicklyError(f"invalid EDITOR: {error}. Check its quoting.") from error
    if not command or not command[0]:
        raise QuicklyError("EDITOR must contain an editor executable")
    executable = shutil.which(command[0])
    if executable is None:
        raise QuicklyError(f"EDITOR executable '{command[0]}' was not found or is not executable")
    command[0] = str(Path(executable).absolute())
    return command


def source_files(root):
    """Find Python and GTK UI source files, skipping generated directories."""
    files = []
    for directory, subdirectories, names in os.walk(root):
        subdirectories[:] = sorted(
            name for name in subdirectories
            if not name.startswith(".") and name not in EXCLUDED_DIRECTORIES
        )
        files.extend(
            Path(directory) / name for name in sorted(names)
            if not name.startswith(".") and Path(name).suffix in SOURCE_SUFFIXES
        )
    return files


def run(args):
    root = find_project_root()
    command = editor_command(os.environ.get("EDITOR"))
    files = source_files(root)
    if not files:
        raise QuicklyError("no Python or GTK UI source files found in the project")
    try:
        result = subprocess.run([*command, *map(str, files)], cwd=root, check=False)
    except OSError as error:
        raise QuicklyError(f"cannot start EDITOR: {error}") from error
    return result.returncode if result.returncode >= 0 else 128 - result.returncode
