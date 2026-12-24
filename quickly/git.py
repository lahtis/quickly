# SPDX-License-Identifier: GPL-3.0-or-later
"""Git operations shared by project commands."""

import shutil
import subprocess
from pathlib import Path

from .errors import QuicklyError


def git(root, *arguments, check=True):
    if not shutil.which("git"):
        raise QuicklyError("git is required for this command")
    try:
        result = subprocess.run(
            ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
        )
    except OSError as error:
        raise QuicklyError(f"cannot run git: {error}") from error
    if check and result.returncode:
        raise QuicklyError(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result


def repository_root(root):
    """Require a repository rooted at the project, without initializing one."""
    result = git(root, "rev-parse", "--show-toplevel", check=False)
    if result.returncode:
        raise QuicklyError("no Git repository found. Run 'git init' in the project directory if desired.")
    if Path(result.stdout.strip()).resolve() != root.resolve():
        raise QuicklyError("the project must be the Git repository root")
    return root
