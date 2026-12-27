# SPDX-License-Identifier: GPL-3.0-or-later
"""Snippet discovery, metadata, planning, and application."""

from __future__ import annotations

import contextlib
import json
import keyword
import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

from .errors import QuicklyError
from .project import package_dir, source_root
from .render import check_name, make_variables, render_file, substitute_path
from .templates import discover_templates, resolve_template, template_defaults

POTFILES = Path("po/POTFILES.in")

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
    def usage(self) -> list[str]:
        value = self.manifest.get("usage", [])
        return [str(item) for item in value] if isinstance(value, list) else []

    def notes_for(self, variables: dict[str, str]) -> tuple[list[str], list[str]]:
        """Return the usage lines and notes with the variables filled in."""
        def fill(lines):
            return [Template(line).safe_substitute(variables) for line in lines]
        return fill(self.usage), fill(self.post_notes)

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
        "item_name": "-".join(words),
        "item_class": "".join(w.capitalize() for w in words),
        "item_title": " ".join(w.capitalize() for w in words),
    }


def _needs_item(snippet: Snippet) -> bool:
    requires_item = snippet.requires_item
    return snippet.name != "about" if requires_item is None else bool(requires_item)


def _item_for(snippet: Snippet, project: dict, item: str | None) -> str | None:
    requires_item = _needs_item(snippet)
    if snippet.name == "about" and project.get("template") == "ubuntu-application":
        if item is None:
            return "about"
        if item != "about":
            raise QuicklyError("'about' does not accept a custom name")
        return "about"
    if requires_item is False and item is not None:
        raise QuicklyError(f"'{snippet.name}' does not accept a custom name")
    if requires_item and item is None:
        raise QuicklyError(f"'{snippet.name}' requires a name")
    if item is not None:
        check_name(item, "name")
    return item


def variables_for(project: dict, snippet: Snippet, item: str | None) -> dict[str, str]:
    item = _item_for(snippet, project, item)
    variables = {**make_variables(project["name"]), "pkg": project["pkg"]}
    defaults = template_defaults(resolve_template(snippet.template)[1], variables)
    variables.update({key: defaults[key] for key in ("description", "summary")})
    for key in ("app_id", "author", "website", "description", "license_name"):
        value = project.get(key)
        if isinstance(value, str) and value:
            variables[key] = value
    if item is not None:
        variables.update(make_item_variables(item))
    return variables


def _rendered_paths(root: Path, project: dict, snippet: Snippet, variables: dict[str, str]):
    """Yield (source, destination relative to the project) for each snippet file."""
    src = source_root(root, project)

    def relative(path: Path) -> Path:
        if src == root and path.parts[:1] == ("src",):
            return Path(*path.parts[1:])
        return path

    for path in sorted(snippet.path.rglob("*")):
        if path.name == "snippet.json" or "__pycache__" in path.parts or path.is_dir():
            continue
        if path.is_symlink():
            raise QuicklyError(f"snippet contains a symlink: {path}")
        yield path, relative(substitute_path(path.relative_to(snippet.path), variables))


def describe_snippet(root: Path, project: dict, kind: str, item: str | None = None) -> tuple[Snippet, list[str], dict]:
    """Return the snippet, the files it creates, and its variables, for help texts."""
    snippet = get_snippet(project.get("template", ""), kind)
    if item is None and _needs_item(snippet):
        variables = {**variables_for(project, snippet, "name"),
                     "item": "<name>", "item_name": "<name>", "item_class": "<Name>", "item_title": "<Name>"}
    else:
        variables = variables_for(project, snippet, item)
    return snippet, [path.as_posix() for _, path in _rendered_paths(root, project, snippet, variables)], variables


def _plan_files(root: Path, project: dict, snippet: Snippet, variables: dict[str, str]) -> list[tuple[Path, Path]]:
    """Return (source, destination) pairs, rejecting paths outside the project."""
    pairs = []
    for path, rendered in _rendered_paths(root, project, snippet, variables):
        target = root / rendered
        # Resolving also catches symlinked directories that lead out of the project.
        if not target.resolve().is_relative_to(root.resolve()):
            raise QuicklyError(f"snippet would write outside project: {rendered}")
        if target.suffix == ".py" and keyword.iskeyword(target.stem):
            raise QuicklyError(f"'{target.stem}' is a reserved word in Python and cannot name a module")
        pairs.append((path, target))
    return pairs


def _translatable(root: Path, project: dict, files: list[Path]) -> list[bytes]:
    """Return the files that belong in po/POTFILES.in, if the project has one."""
    potfiles = root / POTFILES
    if not potfiles.is_file() or not potfiles.resolve().is_relative_to(root.resolve()):
        return []
    package = package_dir(root, project)
    return [path.relative_to(root).as_posix().encode() for path in files
            if path.suffix in (".py", ".ui") and path.is_relative_to(package)]


def _plan_potfiles(root: Path, project: dict, files: list[Path]) -> bytes | None:
    """Return the new po/POTFILES.in content, or None when it needs no change."""
    names = _translatable(root, project, files)
    if not names:
        return None
    content = (root / POTFILES).read_bytes()
    listed = {line.strip() for line in content.splitlines()}
    missing = [name for name in names if name not in listed]
    if not missing:
        return None
    separator = b"\n" if content and not content.endswith(b"\n") else b""
    return content + separator + b"\n".join(missing) + b"\n"


@dataclass(frozen=True)
class Plan:
    """Everything one 'quickly add' would do. Building a plan writes nothing."""

    snippet: Snippet
    variables: dict[str, str]
    license: str | None
    files: list[tuple[Path, Path]]  # (snippet source, project destination)
    updates: dict[Path, bytes]  # existing project file -> new content
    skipped: dict[Path, str]  # existing project file -> why it needs no change
    conflicts: list[Path]  # existing files that the snippet would have to replace

    @property
    def created(self) -> list[Path]:
        return [target for _, target in self.files]

    def problem(self, root: Path) -> str:
        """Return why the plan cannot be carried out, or an empty string."""
        if not self.conflicts:
            return ""
        return "refusing to overwrite existing files: " + ", ".join(
            path.relative_to(root).as_posix() for path in self.conflicts)


def plan_snippet(root: Path, project: dict, kind: str, item: str | None = None) -> Plan:
    """Return what an addition would change, including conflicts with existing files."""
    snippet = get_snippet(project.get("template", ""), kind)
    variables = variables_for(project, snippet, item)
    pairs = _plan_files(root, project, snippet, variables)
    conflicts = [target for _, target in pairs if target.exists()]
    files = [(source, target) for source, target in pairs if target not in conflicts]
    updates, skipped = {}, {}
    potfiles = _plan_potfiles(root, project, [target for _, target in pairs])
    if potfiles is not None:
        updates[root / POTFILES] = potfiles
    elif _translatable(root, project, [target for _, target in pairs]):
        skipped[root / POTFILES] = "already lists the files"
    return Plan(snippet, variables, project.get("license"), files, updates, skipped, conflicts)


def apply_snippet(plan: Plan) -> None:
    """Carry out a plan. On any failure, restore the project to its earlier state."""
    from .commands.license import LICENSE_FILES, mark_generated_files

    originals = {path: path.read_bytes() for path in plan.updates}
    written, directories = [], []
    try:
        for source, target in plan.files:
            missing = [parent for parent in target.parents if not parent.exists()]
            target.parent.mkdir(parents=True, exist_ok=True)
            directories += reversed(missing)
            with target.open("x"):  # Never replace a file that appeared after planning.
                written.append(target)
            render_file(source, target, plan.variables)
        if plan.license in LICENSE_FILES:
            mark_generated_files(written, plan.license)
        for path, content in plan.updates.items():
            path.write_bytes(content)
    except BaseException:  # Also undo when the user presses Ctrl+C.
        for path in written:
            path.unlink(missing_ok=True)
        for directory in reversed(directories):
            with contextlib.suppress(OSError):  # Keep directories that got other files.
                directory.rmdir()
        for path, content in originals.items():
            path.write_bytes(content)
        raise


def add_piece(root: Path, project: dict, kind: str, item: str | None = None):
    """Add snippet to project. Returns (files created, variables)."""
    plan = plan_snippet(root, project, kind, item)
    if plan.conflicts:
        raise QuicklyError(plan.problem(root))
    apply_snippet(plan)
    return plan.created, plan.variables
