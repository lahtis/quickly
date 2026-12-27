# SPDX-License-Identifier: GPL-3.0-or-later
"""Build Debian packages and source archives from project configuration."""

import fnmatch
import gzip
import keyword
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib  # type: ignore[no-redef,import-not-found]

from ..errors import QuicklyError
from ..project import find_project_root, load_project, package_dir
from ..results import complete


@dataclass(frozen=True)
class PackageConfig:
    name: str
    version: str
    description: str
    long_description: str
    maintainer: str
    depends: tuple
    section: str
    priority: str
    architecture: str
    distribution: str
    license: str
    license_file: Path | None
    copyright: str
    changelog: Path | None
    desktop: Path | None
    entry_point: str | None  # None for a library.
    source_exclude: tuple
    binary: str  # Name of the installed package; the source package is called name.


def register(subparsers):
    parser = subparsers.add_parser("package", help="build a .deb package of the project")
    parser.add_argument("--maintainer", help="maintainer as 'Name <email>' (default: project or Git)")
    parser.add_argument("--source", action="store_true", help="also create a source tar.gz archive")
    parser.set_defaults(func=run)


def read_config(root):
    path = root / "pyproject.toml"
    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)
    except (OSError, ValueError) as error:
        raise QuicklyError(f"cannot read {path}: {error}") from error
    if not isinstance(data.get("project"), dict):
        raise QuicklyError(f"{path} needs a [project] table")
    return data


def read_pyproject(root):
    """Return the version and description from the project's metadata."""
    project = read_config(root)["project"]
    version = project.get("version")
    if not isinstance(version, str) or not version:
        raise QuicklyError("no version found in the [project] table of pyproject.toml")
    return version, project.get("description", "")


def deb_name(name):
    return name.replace("_", "-")


def git_maintainer(root):
    def git(key):
        result = subprocess.run(
            ["git", "config", key], cwd=root, capture_output=True, text=True, check=False
        )
        return result.stdout.strip() if result.returncode == 0 else ""

    if shutil.which("git"):
        name, email = git("user.name"), git("user.email")
        if name and email:
            return f"{name} <{email}>"
    return ""


def single_line(value, field):
    if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
        raise QuicklyError(f"{field} must be a nonempty single line")
    return value.strip()


def project_file(root, value, field):
    if value is None:
        return None
    path = Path(single_line(value, field))
    if path.is_absolute() or ".." in path.parts:
        raise QuicklyError(f"{field} must be a path within the project")
    path = root / path
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise QuicklyError(f"{field} file not found in project: {path}")
    return path


def string_list(value, field):
    if not isinstance(value, list):
        raise QuicklyError(f"{field} must be a list of strings")
    return tuple(single_line(item, field) for item in value)


def check_entry_point(entry_point):
    if not entry_point:
        raise QuicklyError("set the application entry point in [project.gui-scripts] or [project.scripts]")
    parts = single_line(entry_point, "entry point").split(":")
    if len(parts) != 2 or not all(
        part.isidentifier() and not keyword.iskeyword(part)
        for part in [*parts[0].split("."), parts[1]]
    ):
        raise QuicklyError(f"invalid entry point: {entry_point}")


def package_config(root, project, maintainer=None):
    data = read_config(root)
    metadata = data["project"]
    tool = data.get("tool", {})
    quickly = tool.get("quickly", {}) if isinstance(tool, dict) else {}
    options = quickly.get("debian") if isinstance(quickly, dict) else None
    if not isinstance(options, dict):
        raise QuicklyError("add a [tool.quickly.debian] table to pyproject.toml")
    name = deb_name(single_line(metadata.get("name"), "project.name"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", name):
        raise QuicklyError(f"invalid Debian package name: {name}")
    version = single_line(metadata.get("version"), "project.version")
    if not re.fullmatch(r"(?:[0-9]+:)?[0-9][A-Za-z0-9.+~]*(?:-[A-Za-z0-9.+~]+)?", version):
        raise QuicklyError(f"invalid Debian version: {version}")
    description = single_line(metadata.get("description"), "project.description")
    long_description = options.get("long-description", description)
    if not isinstance(long_description, str) or not long_description.strip():
        raise QuicklyError("long-description must contain text")
    long_description = long_description.strip()
    maintainer = maintainer or options.get("maintainer") or git_maintainer(root)
    if not maintainer:
        raise QuicklyError("set tool.quickly.debian.maintainer or pass --maintainer 'Name <email>'")
    maintainer = single_line(maintainer, "maintainer")
    if not re.fullmatch(r".+ <[^<>\s]+@[^<>\s]+>", maintainer):
        raise QuicklyError("maintainer must be 'Name <email>'")
    depends = string_list(options.get("depends", []), "tool.quickly.debian.depends")
    architecture = single_line(options.get("architecture", "all"), "architecture")
    section = single_line(options.get("section", "utils"), "section")
    priority = single_line(options.get("priority", "optional"), "priority")
    distribution = single_line(options.get("distribution", "unstable"), "distribution")
    for value, field in ((architecture, "architecture"), (section, "section"),
                         (priority, "priority"), (distribution, "distribution")):
        if not re.fullmatch(r"[a-z0-9][a-z0-9+./-]*", value):
            raise QuicklyError(f"invalid Debian {field}: {value}")
    license_value = metadata.get("license")
    license_file = None
    if isinstance(license_value, dict):
        license_file = project_file(root, license_value.get("file"), "project.license.file")
        license_value = license_value.get("text")
    identifier = project.get("license") or license_value
    if identifier is not None:
        identifier = single_line(identifier, "project license")
    if license_file is None and (root / "LICENSE").is_file():
        license_file = root / "LICENSE"
    if identifier and not license_file:
        raise QuicklyError("the selected project license needs a LICENSE file for packaging")
    copyright_text = options.get("copyright")
    if not copyright_text:
        authors = metadata.get("authors", [])
        names = [author["name"] for author in authors if isinstance(author, dict) and author.get("name")]
        copyright_text = ", ".join(names) if names else "See source files for copyright holders"
    copyright_text = single_line(copyright_text, "copyright")
    library = options.get("library", False)
    if not isinstance(library, bool):
        raise QuicklyError("tool.quickly.debian.library must be true or false")
    entry_point = None
    for table in ("gui-scripts", "scripts"):  # Graphical and command-line programs.
        scripts = metadata.get(table, {})
        if not isinstance(scripts, dict):
            raise QuicklyError(f"[project.{table}] must be a table")
        entry_point = entry_point or scripts.get(metadata["name"])
    if library and entry_point:
        raise QuicklyError("a library has no entry point: remove it or tool.quickly.debian.library")
    if not library:
        check_entry_point(entry_point)
    binary = "python3-" + deb_name(project["pkg"]) if library else name  # Debian's name for Python modules.
    return PackageConfig(
        name, version, description, long_description, maintainer, depends, section, priority, architecture,
        distribution, identifier or ("custom" if license_file else "unlicensed"), license_file, copyright_text,
        project_file(root, options.get("changelog"), "changelog"),
        project_file(root, options.get("desktop-file"), "desktop-file"), entry_point,
        string_list(options.get("source-exclude", []), "source-exclude"), binary,
    )


def build_control(name, version, description, maintainer, *, depends=(), section="utils",
                  priority="optional", architecture="all", long_description=None, source=None):
    fields = [
        f"Package: {deb_name(name)}", f"Version: {version}", f"Section: {section}",
        f"Priority: {priority}", f"Architecture: {architecture}",
    ]
    if source and source != deb_name(name):
        fields.insert(1, f"Source: {source}")
    if depends:
        fields.append(f"Depends: {', '.join(depends)}")
    fields.extend((f"Maintainer: {maintainer}", f"Description: {description}"))
    if long_description:
        fields.extend(" " + (line if line else ".") for line in long_description.splitlines())
    return "\n".join(fields) + "\n"


def release_notes(config):
    if config.changelog is None:
        return ["Local package build."]
    text = config.changelog.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^##\s+([^\n]+)\s*$", text)
    entries = {}
    for heading, content in zip(sections[1::2], sections[2::2]):
        match = re.match(r"\[?([^\]\s]+)\]?(?:\s|$)", heading)
        if match:
            entries[match.group(1)] = content
    body = entries.get(config.version) or entries.get("Unreleased")
    if body is None:
        raise QuicklyError(f"{config.changelog} needs a '{config.version}' or 'Unreleased' section")
    notes = [line.strip().lstrip("-*").strip() for line in body.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    return notes or ["No release notes recorded."]


def changelog_text(config):
    date = format_datetime(datetime.now(timezone.utc))
    notes = "".join(f"  * {note}\n" for note in release_notes(config))
    return (f"{config.name} ({config.version}) {config.distribution}; urgency=medium\n\n"
            f"{notes}\n -- {config.maintainer}  {date}\n")


def copyright_text(config):
    license_name = {
        "GPL-3.0-or-later": "GPL-3+", "GPL-3.0-only": "GPL-3",
        "GPL-2.0-or-later": "GPL-2+", "GPL-2.0-only": "GPL-2",
        "LGPL-3.0-or-later": "LGPL-3+", "LGPL-2.1-or-later": "LGPL-2.1+",
        "Apache-2.0": "Apache-2.0", "MIT": "Expat",
    }.get(config.license, config.license)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+-]*", license_name):
        license_name = "custom"
    lines = [
        "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/",
        "", "Files: *", f"Copyright: {config.copyright}", f"License: {license_name}",
    ]
    if config.license_file:
        common = {"GPL-3+": "GPL-3", "GPL-3": "GPL-3", "GPL-2+": "GPL-2",
                  "GPL-2": "GPL-2", "LGPL-3+": "LGPL-3", "LGPL-2.1+": "LGPL-2.1"}
        lines.extend(("", f"License: {license_name}"))
        if license_name in common:
            lines.append(f" On Debian systems, see /usr/share/common-licenses/{common[license_name]}.")
        else:
            lines.extend(" " + (line if line else ".") for line in config.license_file.read_text(encoding="utf-8").splitlines())
    else:
        lines.append(" No license has been selected for this project.")
    return "\n".join(lines) + "\n"


def fix_permissions(tree):
    for path in [tree, *tree.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)


def stage(root, project, staging, config, control):
    pkg = project["pkg"]
    source = package_dir(root, project)
    if not source.is_dir():
        raise QuicklyError(f"package directory '{pkg}' not found in {root}")
    shutil.copytree(source, staging / "usr/lib/python3/dist-packages" / pkg,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if config.desktop:
        target = staging / "usr/share/applications"
        target.mkdir(parents=True)
        shutil.copyfile(config.desktop, target / f"{config.name}.desktop")
    locale_root = root / "po" / "locale"
    if locale_root.is_dir():
        for mo in sorted(locale_root.rglob("*.mo")):
            target = staging / "usr/share/locale" / mo.relative_to(locale_root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mo, target)
    docs = staging / "usr/share/doc" / config.binary
    docs.mkdir(parents=True)
    (docs / "copyright").write_text(copyright_text(config), encoding="utf-8")
    (docs / "changelog.gz").write_bytes(gzip.compress(changelog_text(config).encode(), mtime=0))
    if config.license_file:
        shutil.copyfile(config.license_file, docs / "LICENSE")
    (staging / "DEBIAN").mkdir()
    (staging / "DEBIAN/control").write_text(control, encoding="utf-8")
    fix_permissions(staging)
    if config.entry_point is None:
        return
    launcher = staging / "usr/bin" / config.name
    launcher.parent.mkdir(parents=True)
    launcher.parent.chmod(0o755)
    module, function = config.entry_point.split(":")
    launcher.write_text(f"#!/usr/bin/python3\nimport sys\n\nfrom {module} import {function}\n\nsys.exit({function}())\n", encoding="utf-8")
    launcher.chmod(0o755)


def build_deb(root, project, maintainer=None):
    """Build the binary package in the project's dist directory."""
    if not shutil.which("dpkg-deb"):
        raise QuicklyError("dpkg-deb not found. This command needs Debian or Ubuntu.")
    config = package_config(root, project, maintainer)
    control = build_control(config.binary, config.version, config.description, config.maintainer,
                            depends=config.depends, section=config.section,
                            priority=config.priority, architecture=config.architecture,
                            long_description=config.long_description, source=config.name)
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    output = dist / f"{config.binary}_{config.version}_{config.architecture}.deb"
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "pkgroot"
        staging.mkdir()
        stage(root, project, staging, config, control)
        result = subprocess.run(["dpkg-deb", "--build", "--root-owner-group", str(staging), str(output)],
                                capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise QuicklyError(f"dpkg-deb failed:\n{result.stderr.strip()}")
    return output


def build_source_archive(root, project, maintainer=None):
    """Archive the project source, excluding build output and configured paths."""
    config = package_config(root, project, maintainer)
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    prefix = f"{config.name}-{config.version}"
    output = dist / f"{prefix}.tar.gz"
    excluded = (".git", ".venv", "venv", "dist", "build", "__pycache__", "*.pyc", "*.egg-info", *config.source_exclude)

    def is_excluded(path):
        relative = path.relative_to(root)
        return any(fnmatch.fnmatch(part, pattern) or fnmatch.fnmatch(relative.as_posix(), pattern)
                   for part in relative.parts for pattern in excluded)

    with tarfile.open(output, "w:gz") as archive:
        for directory, dirs, files in os.walk(root, followlinks=False):
            parent = Path(directory)
            dirs[:] = sorted(name for name in dirs if not is_excluded(parent / name))
            for name in sorted([*files, *(name for name in dirs if (parent / name).is_symlink())]):
                path = parent / name
                if not is_excluded(path) and (path.is_file() or path.is_symlink()):
                    archive.add(path, arcname=f"{prefix}/{path.relative_to(root).as_posix()}", recursive=False)
    return output


def run(args):
    root = find_project_root()
    project = load_project(root)
    output = build_deb(root, project, args.maintainer)
    created = [str(output)]
    print(f"Built {output.relative_to(root)}")
    if args.source:
        archive = build_source_archive(root, project, args.maintainer)
        created.append(str(archive))
        print(f"Built {archive.relative_to(root)}")
    print("Install with:")
    print(f"  sudo apt install ./{output.relative_to(root)}")
    return complete(args, created=created, next_steps=[f"sudo apt install ./{output.relative_to(root)}"])
