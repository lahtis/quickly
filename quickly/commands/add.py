# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly add <kind> <name>: add a new piece (e.g. a window) to the current project."""

import re
from pathlib import Path

from ..errors import QuicklyError
from ..project import find_project_root, load_project
from ..render import check_name, copy_tree, make_variables
from ..results import complete
from .license import LICENSE_FILES, mark_generated_files

SNIPPETS_DIR = Path(__file__).resolve().parent.parent / "snippets"


def register(subparsers):
    parser = subparsers.add_parser("add", help="add a window (or other piece) to the project")
    parser.add_argument("kind", help="what to add, e.g. window")
    parser.add_argument("item", nargs="?", help="name of the new piece, e.g. settings")
    parser.set_defaults(func=run)


def available_kinds(template):
    directory = SNIPPETS_DIR / template
    if not directory.is_dir():
        return []
    return sorted(p.name for p in directory.iterdir() if p.is_dir())


def make_item_variables(item):
    """settings-dialog -> item: settings_dialog, item_class: SettingsDialog,
    item_title: Settings Dialog"""
    words = re.split(r"[-_]+", item)
    return {
        "item": "_".join(words),
        "item_class": "".join(w.capitalize() for w in words),
        "item_title": " ".join(w.capitalize() for w in words),
    }


def add_piece(root, project, kind, item=None):
    """Add the piece to the project at `root`. Returns (files created, variables)."""
    template = project.get("template", "")
    kinds = available_kinds(template)
    if kind not in kinds:
        names = ", ".join(kinds) or "(none)"
        raise QuicklyError(f"cannot add '{kind}' to a '{template}' project. Available: {names}")

    if kind == "about" and item is None:
        item = "about"
    if item is None:
        raise QuicklyError(f"'{kind}' requires a name")
    if kind == "about" and item != "about":
        raise QuicklyError("'about' does not accept a custom name")
    check_name(item, "name")

    variables = {
        **make_variables(project["name"]),
        "pkg": project["pkg"],
        **make_item_variables(item),
    }
    files = copy_tree(SNIPPETS_DIR / template / kind, root, variables)
    if project.get("license") in LICENSE_FILES:
        mark_generated_files(files, project["license"])
    return files, variables


def run(args):
    root = find_project_root()
    project = load_project(root)
    files, v = add_piece(root, project, args.kind, args.item)

    for path in files:
        print(f"Created {path.relative_to(root)}")
    if args.kind == "window":
        print("To open it from your code:")
        print(f"  from .{v['item']}_window import {v['item_class']}Window")
        print(f"  {v['item_class']}Window(transient_for=self).present()")
    elif args.kind == "about":
        print("To open the dialog from your application window:")
        print("  from .about import create_about_dialog")
        print("  create_about_dialog(self).present()")
    steps = []
    if args.kind == "window":
        steps = [f"from .{v['item']}_window import {v['item_class']}Window",
                 f"{v['item_class']}Window(transient_for=self).present()"]
    elif args.kind == "about":
        steps = ["from .about import create_about_dialog", "create_about_dialog(self).present()"]
    return complete(args, created=[str(path) for path in files], next_steps=steps)
