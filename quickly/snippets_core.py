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
from .render import check_metadata, check_name, escape_value, make_variables, render_file, substitute_path
from .templates import discover_templates, resolve_template, template_defaults

POTFILES = Path("po/POTFILES.in")

_VARIABLE_RE = re.compile(r"[a-z][a-z0-9_]*")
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

    def notes_for(self, variables: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
        """Return the usage lines, notes, and notes after wiring, with the variables filled in."""
        def fill(lines):
            return [Template(line).safe_substitute(variables) for line in lines]
        return fill(self.usage), fill(self.post_notes), fill(self.wired_notes)

    @property
    def wired_notes(self) -> list[str]:
        """Notes shown instead of the usage when Quickly connected the snippet itself."""
        value = self.manifest.get("wired_notes", [])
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


def snippet_vars(snippet: Snippet) -> dict[str, dict]:
    """Return the validated 'vars' of a manifest: values the user can set."""
    given = snippet.manifest.get("vars", {})
    if not isinstance(given, dict):
        raise QuicklyError(f"{snippet.path / 'snippet.json'}: 'vars' must be an object")
    for name, options in given.items():
        if not _VARIABLE_RE.fullmatch(name) or not isinstance(options, dict) or not all(
                isinstance(options.get(key, ""), str) for key in ("default", "description", "pattern")):
            raise QuicklyError(f"{snippet.path / 'snippet.json'}: invalid variable '{name}'")
        try:
            re.compile(options.get("pattern", ""))
        except re.error as error:
            raise QuicklyError(f"{snippet.path / 'snippet.json'}: invalid pattern for '{name}': {error}") from error
    return given


def _set_values(snippet: Snippet, variables: dict[str, str], values: dict[str, str]) -> None:
    """Add the snippet's own variables, using the given values or the defaults."""
    available = snippet_vars(snippet)
    for name in values:
        if name not in available:
            names = ", ".join(available) or "(none)"
            raise QuicklyError(f"'{snippet.name}' has no value '{name}' to set. Available: {names}")
    defaults = dict(variables)
    for name, options in available.items():
        if name in defaults:
            raise QuicklyError(f"{snippet.path / 'snippet.json'}: '{name}' is already a variable")
        value = values.get(name, Template(options.get("default", "")).safe_substitute(defaults))
        check_metadata(value, f"value for '{name}'")
        if name in values and options.get("pattern") and not re.fullmatch(options["pattern"], value):
            raise QuicklyError(f"invalid value for '{name}': {options.get('description') or options['pattern']}")
        variables[name] = value


def variables_for(project: dict, snippet: Snippet, item: str | None,
                  values: dict[str, str] | None = None) -> dict[str, str]:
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
    _set_values(snippet, variables, values or {})
    return variables


def _project_path(root: Path, project: dict, path: Path) -> Path:
    """Drop src/ from a snippet path when the project keeps its package in the root."""
    if source_root(root, project) == root and path.parts[:1] == ("src",):
        return Path(*path.parts[1:])
    return path


def _rendered_paths(root: Path, project: dict, snippet: Snippet, variables: dict[str, str]):
    """Yield (source, destination relative to the project) for each snippet file."""
    for path in sorted(snippet.path.rglob("*")):
        if path.name == "snippet.json" or "__pycache__" in path.parts or path.is_dir():
            continue
        if path.is_symlink():
            raise QuicklyError(f"snippet contains a symlink: {path}")
        yield path, _project_path(root, project, substitute_path(path.relative_to(snippet.path), variables))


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
class Operation:
    """Lines to insert before a marker comment in an existing project file."""

    path: Path  # Relative to the project.
    marker: str
    lines: list[str]
    unless: str = ""  # Text in the file that would clash with the lines.


def snippet_operations(root: Path, project: dict, snippet: Snippet, variables: dict[str, str]) -> list[Operation]:
    """Return the validated operations of a manifest with the variables filled in."""
    manifest = snippet.path / "snippet.json"
    given = snippet.manifest.get("operations", [])
    if not isinstance(given, list):
        raise QuicklyError(f"{manifest}: 'operations' must be a list")
    result = []
    for data in given:
        if not isinstance(data, dict) or data.get("operation") != "insert":
            raise QuicklyError(f"{manifest}: the only supported operation is 'insert'")
        file, marker, lines, unless = data.get("file"), data.get("marker"), data.get("lines"), data.get("unless", "")
        if not isinstance(unless, str) or not isinstance(file, str) or not isinstance(marker, str) or not marker.startswith("quickly:") or \
                not isinstance(lines, list) or not lines or not all(isinstance(line, str) for line in lines):
            raise QuicklyError(f"{manifest}: 'insert' needs 'file', 'lines', and a 'marker' that starts with quickly:")
        path = _project_path(root, project, substitute_path(file, variables))
        escaped = {key: escape_value(value, path.suffix) for key, value in variables.items()}
        fill = [Template(line).safe_substitute(escaped) for line in [*lines, unless]]
        result.append(Operation(path, marker, fill[:-1], fill[-1]))
    return result


def _insert(text: str, operation: Operation) -> str | None:
    """Insert the lines before the marker. Return None when they are already in the file."""
    lines = text.split("\n")
    present = [line.strip() for line in lines]
    wanted = [line.strip() for line in operation.lines]
    if any(present[start:start + len(wanted)] == wanted for start in range(len(present))):
        return None
    if operation.unless and operation.unless in text:
        raise QuicklyError(f"{operation.path} already contains {operation.unless}")
    comments = (f"# {operation.marker}", f"<!-- {operation.marker} -->")
    places = [number for number, line in enumerate(present) if line in comments]
    if len(places) != 1:
        found = "is missing from" if not places else "appears more than once in"
        raise QuicklyError(f"the line '# {operation.marker}' {found} {operation.path}")
    line = lines[places[0]]
    indent = line[:len(line) - len(line.lstrip())]
    end = "\r" if line.endswith("\r") else ""
    lines[places[0]:places[0]] = [(indent + new if new else "") + end for new in operation.lines]
    return "\n".join(lines)


def _plan_wiring(root: Path, operations: list[Operation]) -> tuple[dict[Path, bytes], dict[Path, str]]:
    """Return the changed files and those that already have the lines. Raise if any step cannot be done."""
    from .upgrade_core import problem_in

    texts, changed, present = {}, set(), set()
    for operation in operations:
        path = root / operation.path
        if path not in texts:
            if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
                raise QuicklyError(f"{operation.path} was not found")
            try:
                texts[path] = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError as error:
                raise QuicklyError(f"{operation.path} is not UTF-8 text") from error
        result = _insert(texts[path], operation)
        if result is None:
            present.add(path)
        else:
            texts[path] = result
            changed.add(path)
    updates = {path: texts[path].encode("utf-8") for path in texts if path in changed}
    for path, content in updates.items():
        if problem_in(path.name, content):
            raise QuicklyError(f"the lines do not fit in {path.relative_to(root)}")
    return updates, {path: "already connected" for path in texts if path in present - changed}


def _check_requirements(root: Path, project: dict, snippet: Snippet, variables: dict[str, str]) -> None:
    """Reject the addition when a file that the snippet builds on is missing."""
    required = snippet.manifest.get("requires", [])
    if not isinstance(required, list) or not all(isinstance(name, str) for name in required):
        raise QuicklyError(f"{snippet.path / 'snippet.json'}: 'requires' must be a list of files")
    for name in required:
        path = _project_path(root, project, substitute_path(name, variables))
        if not (root / path).is_file():
            raise QuicklyError(f"'{snippet.name}' needs the file {path}, which does not exist")


@dataclass(frozen=True)
class Plan:
    """Everything one 'quickly add' would do. Building a plan writes nothing."""

    snippet: Snippet
    variables: dict[str, str]
    license: str | None
    files: list[tuple[Path, Path]]  # (snippet source, project destination)
    updates: dict[Path, bytes]  # existing project file -> new content
    originals: dict[Path, bytes]  # the same files as they were when the plan was made
    skipped: dict[Path, str]  # existing project file -> why it needs no change
    conflicts: list[Path]  # existing files that the snippet would have to replace
    wired: bool | None = None  # None when the snippet has nothing to connect
    wiring_problem: str = ""  # why the snippet is not connected automatically

    @property
    def created(self) -> list[Path]:
        return [target for _, target in self.files]

    def problem(self, root: Path) -> str:
        """Return why the plan cannot be carried out, or an empty string."""
        if not self.conflicts:
            if self.files or self.updates or not self.wired:
                return ""
            return f"'{self.snippet.name}' is already in the project"
        return "refusing to overwrite existing files: " + ", ".join(
            path.relative_to(root).as_posix() for path in self.conflicts)


def plan_snippet(root: Path, project: dict, kind: str, item: str | None = None, *,
                 values: dict[str, str] | None = None, wire: bool = True) -> Plan:
    """Return what an addition would change, including conflicts with existing files."""
    snippet = get_snippet(project.get("template", ""), kind)
    variables = variables_for(project, snippet, item, values)
    _check_requirements(root, project, snippet, variables)
    operations = snippet_operations(root, project, snippet, variables)
    pairs = _plan_files(root, project, snippet, variables)
    conflicts = [target for _, target in pairs if target.exists()]
    files = [(source, target) for source, target in pairs if target not in conflicts]
    updates, skipped = {}, {}
    potfiles = _plan_potfiles(root, project, [target for _, target in pairs])
    if potfiles is not None:
        updates[root / POTFILES] = potfiles
    elif _translatable(root, project, [target for _, target in pairs]):
        skipped[root / POTFILES] = "already lists the files"
    wired, problem = None, ""
    if operations:
        wired = wire
        if wire:
            try:
                changed, present = _plan_wiring(root, operations)
                updates.update(changed)
                skipped.update(present)
            except QuicklyError as error:  # The user connects the snippet by hand instead.
                wired, problem = False, str(error)
    originals = {path: path.read_bytes() for path in updates}
    return Plan(snippet, variables, project.get("license"), files, updates, originals, skipped, conflicts,
                wired, problem)


def apply_snippet(plan: Plan) -> None:
    """Carry out a plan. On any failure, restore the project to its earlier state."""
    from .commands.license import LICENSE_FILES, mark_generated_files

    for path, content in plan.originals.items():
        if path.read_bytes() != content:
            raise QuicklyError(f"{path.name} changed after the addition was planned. Run the command again.")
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
        for path, content in plan.originals.items():
            path.write_bytes(content)
        raise


def add_piece(root: Path, project: dict, kind: str, item: str | None = None):
    """Add snippet to project. Returns (files created, variables)."""
    plan = plan_snippet(root, project, kind, item)
    if plan.problem(root):
        raise QuicklyError(plan.problem(root))
    apply_snippet(plan)
    return plan.created, plan.variables
