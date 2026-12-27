# SPDX-License-Identifier: GPL-3.0-or-later
"""Copying template directories with placeholders filled in.

Used by 'quickly new' (whole project) and 'quickly add' (single pieces).
"""

import json
import keyword
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from string import Template
from xml.sax.saxutils import escape

from .errors import QuicklyError

# Names: lowercase letters, digits, "-" and "_", starting with a letter.
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")

# At least two dot-separated parts, none starting with a digit.
APP_ID_PATTERN = re.compile(r"[A-Za-z_-][A-Za-z0-9_-]*(\.[A-Za-z_-][A-Za-z0-9_-]*)+")

# Modules outside the standard library that generated applications import.
RESERVED_PACKAGES = {"gi"}

TEMPLATE_NOTICE = "Quickly template source. Emitted files use the selected project license, if any."


def remove_template_notice(text):
    """Remove the source template's license notice from emitted files."""
    spdx = "SPDX-License-Identifier: GPL-3.0-or-later"
    text = text.replace(f"# {spdx}\n# {TEMPLATE_NOTICE}\n", "")
    text = text.replace(f"<!-- {spdx} -->\n<!-- {TEMPLATE_NOTICE} -->\n", "")
    return re.sub(
        rf'^  "_quickly_template_notice": "{re.escape(spdx + "; " + TEMPLATE_NOTICE)}",\n',
        "", text, flags=re.M,
    )


def check_name(name, what="name"):
    if not NAME_PATTERN.match(name):
        raise QuicklyError(
            f"invalid {what} '{name}': use lowercase letters, digits, '-' and '_', "
            "starting with a letter"
        )


def check_project_name(name):
    """Reject names that cannot work as a Python package or a Debian package."""
    check_name(name, "project name")
    package = make_variables(name)["pkg"]
    if len(name) < 2:
        reason = "use at least two characters"
    elif keyword.iskeyword(package):
        reason = "it is a reserved word in Python"
    elif package in sys.stdlib_module_names or package in RESERVED_PACKAGES:
        reason = "it would hide a Python module with the same name"
    else:
        return
    raise QuicklyError(f"invalid project name '{name}': {reason}")


def check_metadata(value, what):
    """Reject characters that cannot be stored in the generated source files."""
    if any(unicodedata.category(character) in ("Cc", "Cs") for character in value):
        raise QuicklyError(f"invalid {what}: use a single line without control characters")


def check_app_id(app_id):
    """Apply the application ID rules of GLib and D-Bus."""
    if len(app_id) > 255 or not APP_ID_PATTERN.fullmatch(app_id):
        raise QuicklyError(
            f"invalid application ID '{app_id}': use a reversed domain name such as "
            "com.example.MyApp, with letters, digits, '-' and '_'"
        )


def make_variables(name):
    """Turn the project name into the values the template files can use.

    my-app -> name: my-app, pkg: my_app, title: My App, class_name: MyApp
    """
    from datetime import datetime
    words = re.split(r"[-_]+", name)
    title = " ".join(w.capitalize() for w in words)
    return {
        "name": name,
        "pkg": "_".join(words),
        "title": title,
        "class_name": "".join(w.capitalize() for w in words),
        "app_id": "org.example." + "".join(w.capitalize() for w in words),
        "author": "",
        "year": str(datetime.now().year),
        "website": "",
        "description": "",  # The template provides the defaults for these two.
        "summary": "",
        "license_name": "",
    }


def substitute_path(path, variables):
    """Replace {{key}} in file and directory names, e.g. {{pkg}}/ -> my_app/."""
    text = str(path)
    for key, value in variables.items():
        text = text.replace("{{" + key + "}}", value)
    return Path(text)


def escape_value(value, suffix):
    """Escape a value for the quoted strings or markup of the target file type."""
    if suffix in (".py", ".json", ".toml"):
        # Python and TOML basic strings accept the escapes that JSON uses.
        value = json.dumps(value, ensure_ascii=False)[1:-1]
        return value.replace("'", "\\'") if suffix == ".py" else value
    if suffix == ".desktop":
        return value.replace("\\", "\\\\")
    if suffix in (".ui", ".xml", ".svg", ".page"):
        return escape(value, {'"': "&quot;", "'": "&apos;"})
    return value


def render_file(source, target, variables):
    """Copy one file, replacing $name-style placeholders in text files."""
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        shutil.copyfile(source, target)  # binary file (e.g. an icon): copy as is
        return
    variables = {key: escape_value(value, target.suffix) for key, value in variables.items()}
    # safe_substitute leaves unknown $words alone instead of failing.
    target.write_text(
        Template(remove_template_notice(text)).safe_substitute(variables), encoding="utf-8"
    )
    shutil.copymode(source, target)


def copy_tree(source_dir, target_dir, variables, *, relative=lambda path: path):
    """Copy all files from source_dir into target_dir, filling in placeholders.

    Refuses to overwrite: if any target file already exists, nothing is written.
    Returns the list of files created.
    """
    source_root = source_dir.resolve()
    pairs = []
    for source in sorted(source_dir.rglob("*")):
        if "__pycache__" in source.parts or not (source.is_file() or source.is_symlink()):
            continue
        if source.is_symlink():
            raise QuicklyError(f"template contains a symlink: {source}")
        resolved = source.resolve()
        if not resolved.is_relative_to(source_root):
            raise QuicklyError(f"template file escapes template directory: {source}")
        path = substitute_path(source.relative_to(source_dir), variables)
        target = target_dir / relative(path)
        if not target.resolve().is_relative_to(target_dir.resolve()):
            raise QuicklyError(f"template would write outside project: {path}")
        pairs.append((source, target))

    existing = [target for _, target in pairs if target.exists()]
    if existing:
        names = ", ".join(str(t) for t in existing)
        raise QuicklyError(f"would overwrite existing files: {names}")

    for source, target in pairs:
        target.parent.mkdir(parents=True, exist_ok=True)
        render_file(source, target, variables)

    return [target for _, target in pairs]
