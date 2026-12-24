# SPDX-License-Identifier: GPL-3.0-or-later
"""Discover bundled and explicitly configured project templates."""

import json
import os
from pathlib import Path

from .errors import QuicklyError
from .render import NAME_PATTERN

PACKAGE_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH_ENV = "QUICKLY_TEMPLATE_PATH"


def template_roots():
    """Return roots with templates/ and optional snippets/ directories."""
    roots = [PACKAGE_DIR]
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    if not config_home.is_absolute():
        config_home = Path.home() / ".config"
    user_root = config_home / "quickly"
    if (user_root / "templates").is_dir():
        roots.append(user_root.resolve())
    for entry in os.environ.get(TEMPLATE_PATH_ENV, "").split(os.pathsep):
        if not entry:
            continue
        root = Path(entry).expanduser()
        if not root.is_absolute() or not root.is_dir():
            raise QuicklyError(f"{TEMPLATE_PATH_ENV} must contain existing absolute directories: {entry}")
        root = root.resolve()
        if root not in roots:
            roots.append(root)
    return roots


def discover_templates():
    """Map unique template names to their owning roots."""
    templates = {}
    for root in template_roots():
        directory = root / "templates"
        if not directory.is_dir():
            raise QuicklyError(f"template root has no templates directory: {root}")
        for path in sorted(directory.iterdir()):
            if not path.is_dir() or path.name.startswith("__"):
                continue
            if not NAME_PATTERN.fullmatch(path.name):
                raise QuicklyError(f"invalid template name: {path.name}")
            if path.name in templates:
                raise QuicklyError(f"duplicate template '{path.name}' in {templates[path.name]} and {root}")
            templates[path.name] = root
    return templates


def resolve_template(name):
    """Return the root and validated metadata for a named template."""
    templates = discover_templates()
    if name not in templates:
        names = ", ".join(sorted(templates)) or "(none)"
        raise QuicklyError(f"unknown template '{name}'. Available: {names}")
    root = templates[name]
    metadata = root / "templates" / name / "quickly.json"
    try:
        data = json.loads(metadata.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise QuicklyError(f"cannot read template metadata {metadata}: {error}") from error
    if not isinstance(data, dict) or data.get("template") != name:
        raise QuicklyError(f"{metadata} must declare template '{name}'")
    if data.get("name") != "$name" or data.get("pkg") != "$pkg":
        raise QuicklyError(f"{metadata} must use $name and $pkg for name and pkg")
    revision = data.get("template_version")
    if type(revision) is not int or revision < 1:
        raise QuicklyError(f"{metadata} needs a positive integer template_version")
    return root, data
