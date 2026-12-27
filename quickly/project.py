# SPDX-License-Identifier: GPL-3.0-or-later
"""Finding and reading the project the user is working in."""

import json
import re
from pathlib import Path

from ._versio import __version__
from .errors import QuicklyError
from .templates import DEFAULTS_KEY, discover_templates, resolve_template

PROJECT_FILE = "quickly.json"
PROJECT_SCHEMA_VERSION = 1


def template_revision(template):
    """Return the bundled template's revision, if it is known."""
    if not isinstance(template, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", template):
        return None
    if template not in discover_templates():
        return None
    _, metadata = resolve_template(template)
    return metadata["template_version"]


def write_creation_metadata(root):
    """Record the generator and schema versions in a newly rendered project."""
    data = load_project(root)
    data.pop(DEFAULTS_KEY, None)
    data["schema_version"] = PROJECT_SCHEMA_VERSION
    data["generator_version"] = __version__
    (root / PROJECT_FILE).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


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
    except (OSError, ValueError) as error:
        raise QuicklyError(f"cannot read {root / PROJECT_FILE}: {error}") from error
    if not isinstance(data, dict):
        raise QuicklyError(f"{root / PROJECT_FILE} must contain a JSON object")
    for key in ("name", "pkg"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise QuicklyError(f"{root / PROJECT_FILE} needs a nonempty '{key}'")
    if not data["pkg"].isidentifier():  # Also used as a path, so "../x" must not pass.
        raise QuicklyError(f"{root / PROJECT_FILE}: 'pkg' must be a Python package name")
    for key in ("schema_version", "template_version"):
        if key in data and (type(data[key]) is not int or data[key] < 1):
            raise QuicklyError(f"{root / PROJECT_FILE}: {key} must be a positive integer")
    if "generator_version" in data and (
        not isinstance(data["generator_version"], str) or not data["generator_version"].strip()
    ):
        raise QuicklyError(f"{root / PROJECT_FILE}: generator_version must be a nonempty string")
    if data.get("schema_version", 0) > PROJECT_SCHEMA_VERSION:
        raise QuicklyError(
            f"{root / PROJECT_FILE} uses a newer project schema "
            f"({data['schema_version']}; supported: {PROJECT_SCHEMA_VERSION}). "
            "Update Quickly before using this project."
        )
    if "template_version" in data:
        supported = template_revision(data.get("template"))
        if supported is not None and data["template_version"] > supported:
            raise QuicklyError(
                f"{root / PROJECT_FILE} uses a newer template revision "
                f"({data['template_version']}; supported: {supported}). "
                "Update Quickly before using this project."
            )
    return data


def source_root(root, project):
    """Return the directory containing the Python package."""
    pkg = project["pkg"]
    if (root / "src" / pkg).is_dir():
        return root / "src"
    return root


def package_dir(root, project):
    """Return the Python package directory for a project."""
    return source_root(root, project) / project["pkg"]
