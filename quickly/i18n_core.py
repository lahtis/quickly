# SPDX-License-Identifier: GPL-3.0-or-later
"""Update the translation files of a project with the gettext tools."""

import contextlib
import locale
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
from .project import package_dir

LANGUAGE = re.compile(r"[a-z]{2,3}(_[A-Z]{2})?(@[a-z]+)?")
# These header lines change without any change in the texts.
VOLATILE = re.compile(rb'^"(POT-Creation-Date|Project-Id-Version):.*\n', re.MULTILINE)

MARKED = {
    ".py": re.compile(r"""(?<!\w)(?:_|n?p?gettext)\(\s*[rRuU]?["']"""),
    ".ui": re.compile(r"""\btranslatable=["'](?:yes|true|1)["']"""),
}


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
    statistics: dict[str, dict[str, int]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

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
    # Without GTK's own rules, gettext uses its copy and says so. The user cannot act on that.
    warnings = "\n".join(line for line in warnings.splitlines() if "a fallback ITS rule file" not in line)
    if warnings.strip():
        print(warnings.strip(), file=sys.stderr)
    # Without this, a template with only ASCII texts would give languages an ASCII file.
    return target.read_bytes().replace(b"charset=CHARSET", b"charset=UTF-8", 1)


def merge(source: Path, template: Path, directory: Path) -> bytes:
    """Return a language's translations with the texts of the template."""
    target = directory / source.name
    run_gettext("msgmerge", ["--quiet", "--add-location=file", "-o", target, source, template], directory)
    return target.read_bytes()


def start(code: str, template: Path, directory: Path) -> bytes:
    """Return an empty translation file for a new language."""
    target = directory / f"{code}.po"
    run_gettext("msginit", ["--no-translator", f"--locale={code}", f"--input={template}", "-o", target], directory)
    return target.read_bytes()


def count(content: bytes, directory: Path) -> dict[str, int]:
    """Return how many texts are translated, need review, and are untranslated."""
    source = directory / "count.po"
    source.write_bytes(content)
    message = run_gettext("msgfmt", ["--statistics", "-o", os.devnull, source], directory)
    numbers = {word: int(number) for number, word in re.findall(r"(\d+) (translated|fuzzy|untranslated)", message)}
    return {"translated": numbers.get("translated", 0), "needs_review": numbers.get("fuzzy", 0),
            "untranslated": numbers.get("untranslated", 0)}


def unlisted(root: Path, project: dict) -> list[str]:
    """Return source files with translatable texts that po/POTFILES.in does not list."""
    listed = set(read_lines(root / "po" / "POTFILES.in"))
    names = []
    for path in sorted(package_dir(root, project).rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.suffix in MARKED and name not in listed and path.is_file():
            if MARKED[path.suffix].search(path.read_text(encoding="utf-8", errors="replace")):
                names.append(name)
    return names


def known_language(code: str) -> bool:
    """Return whether Python's locale data has the language, regardless of its country."""
    return re.split("[_@]", code)[0] in {re.split("[_@.]", name)[0] for name in locale.locale_alias}


def add_language(root: Path, code: str) -> bytes:
    """Return po/LINGUAS with a new language. Languages that only have a .po file are added too."""
    path = root / "po" / "LINGUAS"
    content = path.read_bytes() if path.is_file() else b""
    listed = {name for line in read_lines(path) for name in line.split()}
    missing = sorted({code, *([] if listed else project_languages(root))} - listed)
    separator = b"\n" if content and not content.endswith(b"\n") else b""
    return content + separator + b"".join(name.encode() + b"\n" for name in missing)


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
    plan = UpdatePlan(project["pkg"], languages)
    with tempfile.TemporaryDirectory(prefix="quickly-i18n-") as temporary:
        directory = Path(temporary)
        template = directory / f"{plan.domain}.pot"
        template.write_bytes(plan.set(po / template.name, extract(root, project, directory)))
        for code in languages:
            path = po / f"{code}.po"
            content = merge(path, template, directory) if path.is_file() else start(code, template, directory)
            plan.statistics[code] = count(plan.set(path, content), directory)
            if plan.originals[path] is None and not known_language(code):
                plan.warnings.append(f"'{code}' is not a known language code. If it is wrong, remove it from "
                                     f"po/LINGUAS and delete po/{code}.po.")
    if language:
        plan.set(po / "LINGUAS", add_language(root, language))
    for name in unlisted(root, project):
        plan.warnings.append(f"{name} has translatable texts but is not listed in po/POTFILES.in.")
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
