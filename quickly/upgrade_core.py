# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare a project with its original and current template, and plan an upgrade.

Every file is compared in three versions: the original template (base), the current
template (new), and the project's own file (mine).
"""

from __future__ import annotations

import ast
import contextlib
import difflib
import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python 3.10
    import tomli as tomllib

from .commands.license import LICENSE_FILES, mark_generated_files, set_project_license
from .errors import QuicklyError
from .project import PROJECT_FILE
from .render import copy_tree, make_variables
from .template_history import load_versions, template_files
from .templates import PACKAGE_DIR, discover_templates, resolve_template, template_defaults

OLDEST_REVISION = 3  # Earlier projects keep the package outside src/.
NOTICE = re.compile(rb"Quickly license notice(?: -->)?\n(?:#|<!--) SPDX-License-Identifier: ([^\s]+)")
YEAR = re.compile("(?:©|Copyright \\(c\\)) (\\d{4})")

# Actions that change a file, and actions that are only reported.
UPDATE, MERGE, CONFLICT, ADD = "update", "merge", "conflict", "add"
DELETED, EXISTS = "deleted", "exists"


@dataclass(frozen=True)
class Change:
    path: str
    action: str
    original: bytes | None = None
    content: bytes | None = None
    reason: str = ""

    def diff(self) -> str:
        """Return the change as a unified diff."""
        def lines(data):
            return (data or b"").decode("utf-8", "replace").splitlines(keepends=True)
        name = "/dev/null" if self.original is None else f"a/{self.path}"
        result = difflib.unified_diff(lines(self.original), lines(self.content), name, f"b/{self.path}")
        return "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in result)


@dataclass(frozen=True)
class UpgradePlan:
    root: Path
    template: str
    old_revision: int
    new_revision: int
    changes: list[Change]

    def select(self, *actions) -> list[Change]:
        return [change for change in self.changes if change.action in actions]

    @property
    def writes(self) -> list[Change]:
        return self.select(UPDATE, MERGE, CONFLICT, ADD)


def protected(path: str) -> bool:
    """Files that belong to the project's owner once they exist."""
    return path in ("LICENSE", "CHANGELOG.md", PROJECT_FILE) or path.startswith("po/")


def project_variables(root: Path, project: dict, metadata: dict) -> dict[str, str]:
    """Rebuild the values that were used when the project was created."""
    variables = {**make_variables(project["name"]), "pkg": project["pkg"]}
    defaults = template_defaults(metadata, variables)
    variables.update({key: defaults[key] for key in ("description", "summary")})
    for key in ("app_id", "author", "website", "description"):
        if isinstance(project.get(key), str) and project[key]:
            variables[key] = project[key]
    if variables["description"] != defaults["description"]:
        variables["summary"] = variables["description"]
    variables["year"] = creation_year(root, project)
    return variables


def creation_year(root: Path, project: dict) -> str:
    """The year is not stored, so read it from the generated copyright notices."""
    for path in (root / "src" / project["pkg"] / "about.py", root / "LICENSE"):
        if path.is_file():
            match = YEAR.search(path.read_text(encoding="utf-8", errors="replace"))
            if match:
                return match.group(1)
    return str(datetime.now().year)


def render(files: dict[str, str], project: dict, variables: dict[str, str]) -> dict[str, bytes]:
    """Return the project files that a template version produces for this project."""
    with tempfile.TemporaryDirectory() as directory:
        source, target = Path(directory) / "template", Path(directory) / "project"
        for name, text in files.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        target.mkdir()
        copy_tree(source, target, variables)
        if project.get("license") in LICENSE_FILES:
            (target / PROJECT_FILE).write_text(json.dumps(project), encoding="utf-8")
            set_project_license(target, project["license"])
        return {path.relative_to(target).as_posix(): path.read_bytes()
                for path in sorted(target.rglob("*")) if path.is_file() and path.name != PROJECT_FILE}


def with_notice(name: str, content: bytes, identifier: str | None) -> bytes:
    """Add the license notice that 'quickly new' and 'quickly add' put in source files."""
    if identifier is None:
        return content
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / Path(name).name
        path.write_bytes(content)
        mark_generated_files([path], identifier)
        return path.read_bytes()


def notice_of(content: bytes) -> str | None:
    match = NOTICE.search(content)
    return match.group(1).decode() if match else None


def read_mine(root: Path, name: str) -> bytes | None:
    """Read a project file. Never follow links to files outside the project."""
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise QuicklyError(f"cannot upgrade a symbolic link: {name}")
    if path.exists() and not path.is_file():
        raise QuicklyError(f"expected a file, not a directory: {name}")
    return path.read_bytes() if path.exists() else None


def choose_base(versions: list[dict[str, bytes]], mine: dict[str, bytes | None]) -> dict[str, bytes]:
    """Return the original version that differs least from the project, preferring the latest."""
    def distance(version):
        changed = [(content, mine[name]) for name, content in version.items()
                   if mine.get(name) is not None and mine[name] != content]
        lines = sum(line[:1] in "+-" for old, own in changed for line in difflib.unified_diff(
            old.decode("utf-8", "replace").splitlines(), own.decode("utf-8", "replace").splitlines(), n=0))
        return len(changed), lines
    return min(reversed(versions), key=distance)


def merge(mine: bytes, base: bytes, new: bytes) -> tuple[bytes, bool]:
    """Merge with Git. Return the result and whether it contains conflicts."""
    git = shutil.which("git")
    if not git:
        raise QuicklyError("git was not found. 'quickly upgrade' needs it to merge files.")
    with tempfile.TemporaryDirectory() as directory:
        paths = [Path(directory) / name for name in ("mine", "base", "new")]
        for path, content in zip(paths, (mine, base, new)):
            path.write_bytes(content)
        result = subprocess.run(
            [git, "merge-file", "-p", "-L", "your version", "-L", "original template", "-L", "new template",
             *map(str, paths)], cwd=directory, capture_output=True, check=False)
    if result.returncode < 0 or result.returncode > 127:
        raise QuicklyError(f"git merge-file failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout, result.returncode > 0


def problem_in(name: str, content: bytes) -> str:
    """Return why a merged file cannot work, or an empty string."""
    try:
        if name.endswith(".py"):
            ast.parse(content)
        elif name.endswith((".ui", ".xml", ".svg", ".page")):
            ET.fromstring(content)
        elif name.endswith(".json"):
            json.loads(content)
        elif name.endswith(".toml"):
            tomllib.loads(content.decode("utf-8"))
    except (SyntaxError, ValueError, ET.ParseError) as error:
        return f"the merged file is not valid: {error}"
    return ""


def compare(name: str, mine: bytes | None, base: bytes | None, new: bytes, *, untouched: bool) -> Change | None:
    """Decide what to do with one file. Return None when nothing needs to be done or said."""
    if mine == new or base == new or (protected(name) and (mine is not None or base is not None)):
        return None
    if mine is None:
        return Change(name, ADD, None, new) if base is None else Change(name, DELETED)
    if base is None:
        return Change(name, EXISTS)
    if untouched:
        return Change(name, UPDATE, mine, new)
    content, conflicts = merge(mine, base, new)
    if conflicts:
        return Change(name, CONFLICT, mine, content, "you and the template changed the same lines")
    if content == mine:
        return None
    problem = problem_in(name, content)
    return Change(name, CONFLICT if problem else MERGE, mine, content, problem)


def plan_upgrade(root: Path, project: dict) -> UpgradePlan:
    """Compare every template file and return what an upgrade would do. Writes nothing."""
    template, old = project.get("template"), project.get("template_version")
    if discover_templates().get(template) != PACKAGE_DIR:
        raise QuicklyError(f"only projects made from Quickly's own templates can be upgraded, not '{template}'")
    metadata = resolve_template(template)[1]
    current = metadata["template_version"]
    if old == current:
        return UpgradePlan(root, template, old, current, [])
    versions = [files for revision, files in load_versions(template) if revision == old]
    if old is None or old < OLDEST_REVISION and not versions:
        raise QuicklyError(
            "this project is too old to upgrade automatically: it was created before template revision "
            f"{OLDEST_REVISION}, when the source code was outside src/. Create a new project and move your code there.")
    if not versions:
        raise QuicklyError(f"Quickly has no record of '{template}' revision {old}")
    if not (root / "src" / project["pkg"]).is_dir():
        raise QuicklyError(f"package directory not found: src/{project['pkg']}")

    variables = project_variables(root, project, metadata)
    new = render(template_files(PACKAGE_DIR / "templates" / template), project, variables)
    bases = [render(files, project, variables) for files in versions]
    mine = {name: read_mine(root, name) for name in sorted({*new, *(name for base in bases for name in base)})}
    # Source files have a license notice only when the project had a license at creation.
    notices = {name: notice_of(content) if content is not None else
               project.get("license") if project.get("license") in LICENSE_FILES else None
               for name, content in mine.items()}
    new = {name: with_notice(name, content, notices[name]) for name, content in new.items()}
    bases = [{name: with_notice(name, content, notices[name]) for name, content in base.items()} for base in bases]

    base = choose_base(bases, mine)
    changes = [compare(name, mine[name], base.get(name), content,
                       untouched=any(version.get(name) == mine[name] for version in bases))
               for name, content in new.items()]
    metadata_file = (root / PROJECT_FILE).read_bytes()
    updated = json.dumps({**project, "template_version": current}, indent=2, ensure_ascii=False) + "\n"
    changes.append(Change(PROJECT_FILE, UPDATE, metadata_file, updated.encode()))
    return UpgradePlan(root, template, old, current, [change for change in changes if change])


def apply_upgrade(plan: UpgradePlan) -> None:
    """Write the planned files. On any failure, restore the project to its earlier state."""
    for change in plan.writes:  # The user may have edited files while reading the plan.
        if read_mine(plan.root, change.path) != change.original:
            raise QuicklyError(f"{change.path} changed after the upgrade was planned. Run the command again.")
    touched, directories = [], []
    try:
        for change in plan.writes:
            path = plan.root / change.path
            missing = [parent for parent in path.parents if not parent.exists()]
            path.parent.mkdir(parents=True, exist_ok=True)
            directories += reversed(missing)
            touched.append(change)
            path.write_bytes(change.content)
    except BaseException:  # Also undo when the user presses Ctrl+C.
        for change in touched:
            path = plan.root / change.path
            if change.original is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(change.original)
        for directory in reversed(directories):
            with contextlib.suppress(OSError):
                directory.rmdir()
        raise
