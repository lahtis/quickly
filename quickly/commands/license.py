"""quickly license <identifier>: set the generated project's license."""

import json
import re
from pathlib import Path

from ..errors import QuicklyError
from ..project import PROJECT_FILE, find_project_root, load_project

# License texts are sourced from the system's canonical common-licenses files.
LICENSE_FILES = {
    "GPL-3.0-or-later": ("GPL-3", "GNU General Public License, version 3 or (at your option) any later version"),
    "GPL-3.0-only": ("GPL-3", "GNU General Public License, version 3 only"),
    "GPL-2.0-or-later": ("GPL-2", "GNU General Public License, version 2 or (at your option) any later version"),
    "GPL-2.0-only": ("GPL-2", "GNU General Public License, version 2 only"),
    "LGPL-3.0-or-later": ("LGPL-3", "GNU Lesser General Public License, version 3 or (at your option) any later version"),
    "LGPL-2.1-or-later": ("LGPL-2.1", "GNU Lesser General Public License, version 2.1 or (at your option) any later version"),
    "AGPL-3.0-or-later": ("AGPL-3", "GNU Affero General Public License, version 3 or (at your option) any later version"),
    "MPL-2.0": ("MPL-2.0", "Mozilla Public License, version 2.0"),
    "Apache-2.0": ("Apache-2.0", "Apache License, version 2.0"),
    "MIT": ("MIT", "MIT License"),
    "BSD-3-Clause": ("BSD-3-Clause", "BSD 3-Clause License"),
    "BSD-2-Clause": ("BSD-2-Clause", "BSD 2-Clause License"),
    "ISC": ("ISC", "ISC License"),
}


def register(subparsers):
    parser = subparsers.add_parser("license", help="set the license of the current project")
    parser.add_argument("identifier", help="SPDX identifier, e.g. GPL-3.0-or-later or MIT")
    parser.set_defaults(func=run)


def license_text(identifier):
    if identifier not in LICENSE_FILES:
        choices = ", ".join(LICENSE_FILES)
        raise QuicklyError(f"unsupported license '{identifier}'. Supported licenses: {choices}")
    filename, _ = LICENSE_FILES[identifier]
    path = Path("/usr/share/common-licenses") / filename
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise QuicklyError(f"license text '{filename}' is not installed at {path}") from error


def run(args):
    root = find_project_root()
    project = load_project(root)
    identifier = args.identifier
    text = license_text(identifier)

    (root / "LICENSE").write_text(text, encoding="utf-8")
    project["license"] = identifier
    (root / PROJECT_FILE).write_text(
        json.dumps(project, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        content = pyproject.read_text(encoding="utf-8")
        if re.search(r'^license\s*=\s*"[^"]*"', content, re.M):
            content = re.sub(
                r'^(license\s*=\s*)"[^"]*"', rf'\g<1>"{identifier}"', content, flags=re.M
            )
        else:
            match = re.search(r'^\[project\]\s*$', content, re.M)
            if match:
                content = content[: match.end()] + f'\nlicense = "{identifier}"' + content[match.end() :]
        pyproject.write_text(content, encoding="utf-8")

    print(f"Set project license to {identifier}")
    return 0
