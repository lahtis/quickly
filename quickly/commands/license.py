# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly license <identifier>: set the generated project's license."""

import json
import re
from datetime import datetime
from pathlib import Path

from ..errors import QuicklyError
from ..project import PROJECT_FILE, find_project_root, load_project, package_dir
from ..results import complete, json_enabled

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

# SPDX license strings in pyproject.toml need a newer setuptools than the template asks for.
TEMPLATE_REQUIREMENT = 'requires = ["setuptools>=64"]'
SPDX_REQUIREMENT = 'requires = ["setuptools>=77.0.3"]'

BUILTIN_LICENSE_NAMES = {"MIT", "ISC", "BSD-2-Clause", "BSD-3-Clause"}
LICENSE_FILES = {
    identifier: details
    for identifier, details in LICENSE_FILES.items()
    if details[0] in BUILTIN_LICENSE_NAMES
    or (Path("/usr/share/common-licenses") / details[0]).is_file()
}
LICENSE_DESCRIPTIONS = {
    identifier: description for identifier, (_, description) in LICENSE_FILES.items()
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
    if filename in BUILTIN_LICENSE_NAMES:
        return BUILTIN_LICENSE_TEXT[filename]
    path = Path("/usr/share/common-licenses") / filename
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise QuicklyError(f"license text '{filename}' is not installed at {path}") from error


HOLDER_PLACEHOLDER = "[fullname]"
HOLDER_HINT = (
    'LICENSE has no copyright holder. Set "author" in quickly.json and run '
    "'quickly license {identifier}' again, or edit LICENSE."
)


def fill_copyright(text, author):
    """Fill the year and, when known, the copyright holder in a license text."""
    text = text.replace("[year]", str(datetime.now().year))
    return text.replace(HOLDER_PLACEHOLDER, author) if author else text


def holder_hint(root, identifier):
    """Return a hint when LICENSE still needs a copyright holder, or None."""
    if LICENSE_FILES[identifier][0] not in BUILTIN_LICENSE_NAMES:
        return None
    if HOLDER_PLACEHOLDER not in (root / "LICENSE").read_text(encoding="utf-8"):
        return None
    return HOLDER_HINT.format(identifier=identifier)


def mark_generated_files(files, identifier):
    """Add the selected license notice to newly generated source and UI files."""
    for path in files:
        if path.suffix not in {".py", ".ui"}:
            continue
        content = path.read_text(encoding="utf-8")
        if path.suffix == ".ui":
            notice = f"<!-- Quickly license notice -->\n<!-- SPDX-License-Identifier: {identifier} -->\n"
            end = content.find("\n") if content.startswith("<?xml") else -1
            offset = end + 1 if end >= 0 else 0
        else:
            notice = f"# Quickly license notice\n# SPDX-License-Identifier: {identifier}\n"
            offset = 0
        path.write_text(content[:offset] + notice + content[offset:], encoding="utf-8")


def refresh_license_notices(root, project, identifier):
    """Update only notices previously inserted by Quickly."""
    package = package_dir(root, project)
    if not package.is_dir():
        return
    pattern = r'(?m)(^# Quickly license notice\n# SPDX-License-Identifier: |^<!-- Quickly license notice -->\n<!-- SPDX-License-Identifier: )[^\n]*?(?= -->|\n)'
    for path in package.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".ui"}:
            content = path.read_text(encoding="utf-8")
            updated = re.sub(pattern, lambda match: match.group(1) + identifier, content)
            if updated != content:
                path.write_text(updated, encoding="utf-8")


BUILTIN_LICENSE_TEXT = {
    "MIT": """MIT License

Copyright (c) [year] [fullname]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the \"Software\"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""",
    "ISC": """ISC License

Copyright (c) [year], [fullname]

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED \"AS IS\" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY
SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER
RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT,
NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE
USE OR PERFORMANCE OF THIS SOFTWARE.
""",
    "BSD-2-Clause": """BSD 2-Clause License

Copyright (c) [year], [fullname]
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS \"AS IS\"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
""",
    "BSD-3-Clause": """BSD 3-Clause License

Copyright (c) [year], [fullname]
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS \"AS IS\"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
""",
}


def set_project_license(root, identifier):
    """Apply a license to a generated project and its managed metadata."""
    project = load_project(root)
    text = license_text(identifier)
    if LICENSE_FILES[identifier][0] in BUILTIN_LICENSE_NAMES:
        author = project.get("author")
        text = fill_copyright(text, author.strip() if isinstance(author, str) else "")

    (root / "LICENSE").write_text(text, encoding="utf-8")
    refresh_license_notices(root, project, identifier)
    project["license"] = identifier
    (root / PROJECT_FILE).write_text(
        json.dumps(project, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        content = pyproject.read_text(encoding="utf-8")
        section = re.search(r'(^\[project\][^\S\n]*\n)(.*?)(?=^\[|\Z)', content, re.M | re.S)
        if section:
            body = section.group(2)
            license_line = f'license = "{identifier}"'
            if re.search(r'^license\s*=', body, re.M):
                body = re.sub(r'^license\s*=.*$', license_line, body, count=1, flags=re.M)
            else:
                body = license_line + "\n" + body
            content = content[: section.start(2)] + body + content[section.end(2) :]
            content = content.replace(TEMPLATE_REQUIREMENT, SPDX_REQUIREMENT, 1)
            pyproject.write_text(content, encoding="utf-8")

    readme = root / "README.md"
    if readme.is_file():
        content = readme.read_text(encoding="utf-8")
        notice = (
            f"Licensed under {LICENSE_DESCRIPTIONS[identifier]}. "
            "See `LICENSE` for the full license text."
        )
        content = re.sub(
            r'(?s)(<!-- quickly:license:start -->).*?(<!-- quickly:license:end -->)',
            lambda match: f"{match.group(1)}\n{notice}\n{match.group(2)}",
            content,
        )
        readme.write_text(content, encoding="utf-8")


def run(args):
    root = find_project_root()
    identifier = args.identifier
    before = {}
    if json_enabled(args):
        project = load_project(root)
        candidates = [root / name for name in ("LICENSE", PROJECT_FILE, "pyproject.toml", "README.md")]
        package = package_dir(root, project)
        if package.is_dir():
            candidates.extend(path for path in package.rglob("*")
                              if path.is_file() and path.suffix in {".py", ".ui"})
        before = {path: path.read_bytes() if path.is_file() else None for path in candidates}
    set_project_license(root, identifier)

    print(f"Set project license to {identifier}")
    hint = holder_hint(root, identifier)
    if hint:
        print(hint)
    created, modified = [], []
    for path, previous in before.items():
        if path.is_file() and path.read_bytes() != previous:
            (created if previous is None else modified).append(str(path))
    return complete(args, created=created, modified=modified,
                    next_steps=[hint] if hint else [], data={"license": identifier})
