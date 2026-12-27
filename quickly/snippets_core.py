# SPDX-License-Identifier: GPL-3.0-or-later
"""Snippet discovery, metadata, planning, and application."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .errors import QuicklyError
from .project import source_root
from .render import check_name, make_variables
from .templates import discover_templates, resolve_template

_NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._+-]*\Z")


@dataclass(frozen=True)
class Snippet:
    name: str
    template: str
    path: Path
    manifest: dict

    @property
    def description(self) -> str:
        value = self.manifest.get("description", "")
        return value if isinstance(value, str) else ""

    @property
    def post_notes(self) -> list[str]:
        value = self.manifest.get("post_notes", [])
        return [str(item) for item in value] if isinstance(value, list) else []

    @property
    def requires_item(self):
        return self.manifest.get("requires_item")


def _read_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise QuicklyError(f"cannot read snippet manifest {path}: {error}") from error
    if not isinstance(data, dict):
        raise QuicklyError(f"snippet manifest must be a JSON object: {path}")
    return data


def _default_manifest(name: str) -> dict:
    defaults = {
        "window": {
            "name": "window",
            "version": 1,
            "description": "Add a new application window.",
            "requires_item": True,
        },
        "about": {
            "name": "about",
            "version": 1,
            "description": "Add an About dialog.",
            "requires_item": False,
        },
    }
    return defaults.get(name, {"name": name, "version": 1, "description": "", "requires_item": True})


def discover_snippets(template: str) -> list[Snippet]:
    if template not in discover_templates():
        return []
    template_root, _ = resolve_template(template)
    directory = template_root / "snippets" / template
    if not directory.is_dir():
        return []
    snippets = []
    for path in sorted(directory.iterdir()):
        if not path.is_dir() or not _NAME_RE.fullmatch(path.name):
            continue
        manifest_path = path / "snippet.json"
        manifest = _read_manifest(manifest_path) if manifest_path.is_file() else _default_manifest(path.name)
        manifest.setdefault("name", path.name)
        manifest.setdefault("version", 1)
        manifest.setdefault("description", "")
        if manifest.get("name") != path.name:
            raise QuicklyError(f"snippet manifest name {manifest.get('name')!r} does not match directory {path.name!r}")
        snippets.append(Snippet(name=path.name, template=template, path=path, manifest=manifest))
    return snippets


def get_snippet(template: str, name: str) -> Snippet:
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        names = ", ".join(s.name for s in discover_snippets(template)) or "(none)"
        raise QuicklyError(f"cannot add '{name}' to a '{template}' project. Available: {names}")
    snippets = {snippet.name: snippet for snippet in discover_snippets(template)}
    if name not in snippets:
        names = ", ".join(snippets) or "(none)"
        raise QuicklyError(f"cannot add '{name}' to a '{template}' project. Available: {names}")
    return snippets[name]


def make_item_variables(item: str) -> dict[str, str]:
    words = re.split(r"[-_]+", item)
    return {
        "item": "_".join(words),
        "item_class": "".join(w.capitalize() for w in words),
        "item_title": " ".join(w.capitalize() for w in words),
    }


def _item_for(snippet: Snippet, project: dict, item: str | None) -> str | None:
    requires_item = snippet.requires_item
    if requires_item is None:
        requires_item = snippet.name not in ("about",)
    if snippet.name == "about" and project.get("template") == "ubuntu-application":
        if item is None:
            return "about"
        if item != "about":
            raise QuicklyError("'about' does not accept a custom name")
        return "about"
    if requires_item and item is None:
        raise QuicklyError(f"'{snippet.name}' requires a name")
    if item is not None:
        check_name(item, "name")
    return item


def variables_for(project: dict, snippet: Snippet, item: str | None) -> dict[str, str]:
    item = _item_for(snippet, project, item)
    variables = {**make_variables(project["name"]), "pkg": project["pkg"]}
    for key in ("author", "website", "description", "license_name"):
        value = project.get(key)
        if isinstance(value, str) and value:
            variables[key] = value
    if item is not None:
        variables.update(make_item_variables(item))
    return variables


def plan_files(root: Path, project: dict, snippet: Snippet, item: str | None = None) -> list[Path]:
    """Return destination paths that would be created."""
    variables = variables_for(project, snippet, item)
    src = source_root(root, project)

    def relative(path: Path) -> Path:
        if src == root and path.parts[:1] == ("src",):
            return Path(*path.parts[1:])
        return path

    from .render import substitute_path

    source = snippet.path
    targets = []
    paths = [source] if source.is_file() else sorted(source.rglob("*"))
    for path in paths:
        if path.name == "snippet.json" or path.is_dir():
            continue
        if path.is_symlink():
            raise QuicklyError(f"snippet contains a symlink: {path}")
        rel = path.relative_to(source)
        rendered = substitute_path(rel, variables)
        targets.append(root / relative(rendered))
    conflicts = [t for t in targets if t.exists()]
    if conflicts:
        names = ", ".join(str(p.relative_to(root)) for p in conflicts[:5])
        raise QuicklyError(f"refusing to overwrite existing files: {names}")
    return targets


def add_piece(root: Path, project: dict, kind: str, item: str | None = None):
    """Add snippet to project. Returns (files created, variables)."""
    snippet = get_snippet(project.get("template", ""), kind)
    variables = variables_for(project, snippet, item)
    plan_files(root, project, snippet, item)  # validates/conflict check

    src = source_root(root, project)

    def relative(path: Path) -> Path:
        if src == root and path.parts[:1] == ("src",):
            return Path(*path.parts[1:])
        return path

    from .render import render_file, substitute_path

    created = []
    for path in sorted(snippet.path.rglob("*")):
        if path.name == "snippet.json" or path.is_dir():
            continue
        if path.is_symlink():
            raise QuicklyError(f"snippet contains a symlink: {path}")
        rel = path.relative_to(snippet.path)
        dest = root / relative(substitute_path(rel, variables))
        if dest.exists():
            raise QuicklyError(f"refusing to overwrite existing file: {dest.relative_to(root)}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        render_file(path, dest, variables)
        created.append(dest)
    from .commands.license import LICENSE_FILES, mark_generated_files
    if project.get("license") in LICENSE_FILES:
        mark_generated_files(created, project["license"])
    return created, variables
