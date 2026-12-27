# SPDX-License-Identifier: GPL-3.0-or-later
"""Earlier contents of the bundled templates, used by 'quickly upgrade'.

Each templates/<name>.history.json lists the versions of one template and stores every
distinct file content once. scripts/record_template.py adds new revisions.
"""

import hashlib
import json

from .errors import QuicklyError
from .project import PROJECT_FILE
from .render import TEMPLATE_NOTICE
from .templates import PACKAGE_DIR, resolve_template

TEMPLATES = PACKAGE_DIR / "templates"


def history_path(name):
    return TEMPLATES / f"{name}.history.json"


def bundled_templates():
    return sorted(path.name for path in TEMPLATES.iterdir() if path.is_dir() and not path.name.startswith("__"))


def template_files(directory):
    """Return the template's files as {path: text}, without its metadata file."""
    return {
        path.relative_to(directory).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(directory.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path != directory / PROJECT_FILE
    }


def load_versions(name):
    """Return the recorded versions, oldest first, as (revision, {path: text}) pairs."""
    try:
        data = json.loads(history_path(name).read_text(encoding="utf-8"))
        return [(version["revision"], {path: data["contents"][key] for path, key in version["files"].items()})
                for version in data["versions"]]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise QuicklyError(f"cannot read template history {history_path(name)}: {error}") from error


def save_versions(name, versions):
    contents, entries = {}, []
    for revision, files in versions:
        keys = {}
        for path, text in sorted(files.items()):
            keys[path] = hashlib.sha256(text.encode()).hexdigest()[:16]
            contents[keys[path]] = text
        entries.append({"revision": revision, "files": keys})
    data = {
        "_quickly_template_notice": f"SPDX-License-Identifier: GPL-3.0-or-later; {TEMPLATE_NOTICE}",
        "template": name, "versions": entries, "contents": contents,
    }
    history_path(name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def unrecorded_change(name):
    """Return what is wrong with the recorded history, or None when it is current."""
    revision = resolve_template(name)[1]["template_version"]
    files = template_files(TEMPLATES / name)
    versions = load_versions(name)
    if versions and revision < versions[-1][0]:
        return f"{name}: template_version {revision} is older than the recorded history"
    recorded = [contents for number, contents in versions if number == revision]
    if not recorded:
        return f"{name}: revision {revision} is not recorded. Run scripts/record_template.py"
    if recorded[-1] != files:
        return (f"{name} has changed since revision {revision} was recorded. Increase template_version "
                "in its quickly.json and run scripts/record_template.py")
    return None


def record(name):
    """Add the template's current revision to its history. Return whether it was new."""
    revision = resolve_template(name)[1]["template_version"]
    versions = load_versions(name)
    if versions and revision <= versions[-1][0]:
        problem = unrecorded_change(name)
        if problem:
            raise QuicklyError(problem)
        return False
    save_versions(name, [*versions, (revision, template_files(TEMPLATES / name))])
    return True
