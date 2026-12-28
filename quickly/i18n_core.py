# SPDX-License-Identifier: GPL-3.0-or-later
"""Update the translation files of a project with the gettext tools."""

import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .commands.package import read_pyproject
from .errors import QuicklyError

LANGUAGE = re.compile(r"[a-z]{2,3}(_[A-Z]{2})?(@[a-z]+)?")
# These header lines change without any change in the texts.
VOLATILE = re.compile(rb'^"(POT-Creation-Date|Project-Id-Version):.*\n', re.MULTILINE)


def read_lines(path: Path) -> list[str]:
    """Return the lines of a list file without comments and blank lines."""
    if not path.is_file():
        return []
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def project_languages(root: Path) -> list[str]:
    """Return the languages in po/LINGUAS, or those with a .po file when it lists none."""
    listed = [code for line in read_lines(root / "po" / "LINGUAS") for code in line.split()]
    return list(dict.fromkeys(listed)) or sorted(path.stem for path in (root / "po").glob("*.po"))


@dataclass
class UpdatePlan:
    """The new contents of the translation files. Files that need no change are left out."""

    domain: str
    languages: list[str]
    writes: dict[Path, bytes] = field(default_factory=dict)
    originals: dict[Path, bytes | None] = field(default_factory=dict)

    @property
    def created(self) -> list[Path]:
        return [path for path in self.writes if self.originals[path] is None]

    @property
    def updated(self) -> list[Path]:
        return [path for path in self.writes if self.originals[path] is not None]

    def set(self, path: Path, content: bytes) -> bytes:
        """Plan a file, keeping the current content if no text changed. Return what the file will have."""
        self.originals[path] = path.read_bytes() if path.is_file() else None
        current = self.originals[path]
        if current is not None and VOLATILE.sub(b"", current) == VOLATILE.sub(b"", content):
            return current
        self.writes[path] = content
        return content


def run_gettext(tool: str, arguments: list, cwd: Path) -> str:
    """Run a gettext tool and return its messages, which are always in English."""
    executable = shutil.which(tool)
    if executable is None:
        raise QuicklyError(f"{tool} not found. Install gettext tools (for example: sudo apt install gettext).")
    result = subprocess.run([executable, *map(str, arguments)], cwd=cwd, env=dict(os.environ, LC_ALL="C"),
                            capture_output=True, text=True, errors="replace", check=False)
    if result.returncode != 0:
        raise QuicklyError(f"{tool} failed: {result.stderr.strip()}")
    return result.stderr


def extract(root: Path, project: dict, directory: Path) -> bytes:
    """Return a new translation template with the texts of the files in po/POTFILES.in."""
    potfiles = root / "po" / "POTFILES.in"
    sources = read_lines(potfiles)
    if not sources:
        raise QuicklyError("po/POTFILES.in lists no source files. Add the files that contain translatable texts.")
    missing = [name for name in sources if not (root / name).is_file()]
    if missing:
        raise QuicklyError(f"po/POTFILES.in lists missing files: {', '.join(missing)}. Correct the list and try again.")
    target = directory / "messages.pot"
    warnings = run_gettext("xgettext", [
        "--from-code=UTF-8", "--keyword=_", "--add-comments=TRANSLATORS", "--add-location=file", "--force-po",
        f"--package-name={project['name']}", f"--package-version={read_pyproject(root)[0]}",
        f"--files-from={potfiles}", "-o", target,
    ], root)
    if warnings:
        print(warnings.strip(), file=sys.stderr)
    # Without this, a template with only ASCII texts would give languages an ASCII file.
    return target.read_bytes().replace(b"charset=CHARSET", b"charset=UTF-8", 1)


def merge(source: Path, template: Path, directory: Path) -> bytes:
    """Return a language's translations with the texts of the template."""
    target = directory / source.name
    run_gettext("msgmerge", ["--quiet", "--add-location=file", "-o", target, source, template], directory)
    return target.read_bytes()


def plan_update(root: Path, project: dict, language: str | None = None) -> UpdatePlan:
    """Compute new translation files without changing the project."""
    po = root / "po"
    if not po.is_dir():
        raise QuicklyError(f"no po/ directory found in {root}. This project has no translations to update.")
    if not po.resolve().is_relative_to(root.resolve()):
        raise QuicklyError("po/ is outside the project")
    languages = [language] if language else project_languages(root)
    for code in languages:
        if not LANGUAGE.fullmatch(code):
            raise QuicklyError(f"invalid language code '{code}'. Use a code such as fi, pt_BR, or sr@latin.")
        if not (po / f"{code}.po").is_file():
            raise QuicklyError(f"translation file not found: {po / f'{code}.po'}")
    plan = UpdatePlan(project["pkg"], languages)
    with tempfile.TemporaryDirectory(prefix="quickly-i18n-") as temporary:
        directory = Path(temporary)
        template = directory / f"{plan.domain}.pot"
        template.write_bytes(plan.set(po / template.name, extract(root, project, directory)))
        for code in languages:
            plan.set(po / f"{code}.po", merge(po / f"{code}.po", template, directory))
    return plan


def apply_update(plan: UpdatePlan) -> None:
    """Write the planned files. On any failure, restore the earlier ones."""
    for path in plan.writes:
        if (path.read_bytes() if path.is_file() else None) != plan.originals[path]:
            raise QuicklyError(f"{path.name} changed during the update. Run the command again.")
    touched = []
    try:
        for path, content in plan.writes.items():
            touched.append(path)
            path.write_bytes(content)
    except BaseException:  # Also undo when the user presses Ctrl+C.
        for path in touched:
            with contextlib.suppress(OSError):
                if plan.originals[path] is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(plan.originals[path])
        raise
