# SPDX-License-Identifier: GPL-3.0-or-later
"""Finding and reading the project the user is working in."""

import json
from pathlib import Path

from .errors import QuicklyError

PROJECT_FILE = "quickly.json"


def find_project_root(start=None):
    """Walk up from `start` (default: current directory) until quickly.json is found."""
    start = Path(start or Path.cwd()).resolve()
    for directory in [start, *start.parents]:
        if (directory / PROJECT_FILE).is_file():
            return directory
    raise QuicklyError(
        f"no {PROJECT_FILE} found here or in a parent directory. "
        "Run this inside a project created with 'quickly new'."
    )


def load_project(root):
    """Return the project's settings (name, pkg, template) as a dict."""
    try:
        data = json.loads((root / PROJECT_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise QuicklyError(f"cannot read {root / PROJECT_FILE}: {error}") from error
    if not isinstance(data, dict):
        raise QuicklyError(f"{root / PROJECT_FILE} must contain a JSON object")
    for key in ("name", "pkg"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise QuicklyError(f"{root / PROJECT_FILE} needs a nonempty '{key}'")
    return data
