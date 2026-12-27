# SPDX-License-Identifier: GPL-3.0-or-later
"""List and inspect available snippets."""

from ..errors import QuicklyError
from ..project import find_project_root, load_project
from ..results import complete
from ..snippets_core import discover_snippets


def register(subparsers):
    parser = subparsers.add_parser("snippet", help="list available snippets")
    subs = parser.add_subparsers(dest="snippet_command", metavar="<command>")
    list_parser = subs.add_parser("list", help="list snippets for the current project template")
    list_parser.set_defaults(func=run)
    parser.set_defaults(func=run)


def run(args):
    if getattr(args, "snippet_command", None) not in (None, "list"):
        raise QuicklyError("usage: quickly snippet list")
    root = find_project_root()
    project = load_project(root)
    template = project.get("template", "")
    snippets = discover_snippets(template)
    lines = []
    for snippet in snippets:
        desc = f" - {snippet.description}" if snippet.description else ""
        line = f"{snippet.name}{desc}"
        print(line)
        lines.append(line)
    if not snippets:
        print(f"No snippets available for template '{template}'.")
    data = {
        "template": template,
        "snippets": [
            {"name": s.name, "description": s.description, "requires_item": s.requires_item}
            for s in snippets
        ],
    }
    return complete(args, message="\n".join(lines) if lines else f"No snippets available for template '{template}'.",
                    data=data)
