# SPDX-License-Identifier: GPL-3.0-or-later
"""Add a snippet (window, about, etc.) to the current project."""

from ..project import find_project_root, load_project
from ..results import complete
from ..snippets_core import add_piece, apply_snippet, discover_snippets, make_item_variables, plan_snippet  # noqa: F401


def register(subparsers):
    parser = subparsers.add_parser("add", help="add a window (or other piece) to the project")
    parser.add_argument("kind", nargs="?", help="what to add (or use --list)")
    parser.add_argument("item", nargs="?", help="name of the new piece, e.g. settings")
    parser.add_argument("--list", action="store_true", help="list available snippets")
    parser.add_argument("--dry-run", action="store_true", help="show the changes without writing files")
    parser.set_defaults(func=run)


def available_kinds(template):
    return [snippet.name for snippet in discover_snippets(template)]


def run(args):
    root = find_project_root()
    project = load_project(root)
    template = project.get("template", "")

    if args.list or args.kind is None:
        snippets = discover_snippets(template)
        lines = []
        for snippet in snippets:
            desc = f" - {snippet.description}" if snippet.description else ""
            lines.append(f"{snippet.name}{desc}")
            print(f"{snippet.name}{desc}")
        if not snippets:
            print(f"No snippets available for template '{template}'.")
        data = {
            "template": template,
            "snippets": [
                {"name": s.name, "description": s.description, "requires_item": s.requires_item}
                for s in snippets
            ],
        }
        return complete(args, message="\n".join(lines) if lines else f"No snippets available for template '{template}'.", data=data)

    plan = plan_snippet(root, project, args.kind, args.item)
    snippet, v, files, modified = plan.snippet, plan.variables, plan.created, list(plan.updates)
    if args.dry_run:
        for path in files:
            print(f"Would create {path.relative_to(root)}")
        for path in modified:
            print(f"Would update {path.relative_to(root)}")
        return complete(args, data={"snippet": snippet.name, "template": template, "dry_run": True,
                                    "planned_outputs": [str(path) for path in files],
                                    "planned_updates": [str(path) for path in modified]})
    apply_snippet(plan)

    for path in files:
        print(f"Created {path.relative_to(root)}")
    for path in modified:
        print(f"Updated {path.relative_to(root)}")

    # post-notes / guidance
    steps = list(snippet.post_notes)
    if project["template"] == "ubuntu-application" and args.kind == "window":
        msg = [
            "To open it from your code:",
            f"  from .{v['item']}_window import {v['item_class']}Window",
            f"  {v['item_class']}Window(transient_for=self).present()",
        ]
        for line in msg:
            print(line)
        steps = [f"from .{v['item']}_window import {v['item_class']}Window",
                 f"{v['item_class']}Window(transient_for=self).present()"]
    elif project["template"] == "ubuntu-application" and args.kind == "about":
        msg = [
            "To open the dialog from your application window:",
            "  from .about import create_about_dialog",
            "  create_about_dialog(self).present()",
        ]
        for line in msg:
            print(line)
        steps = ["from .about import create_about_dialog", "create_about_dialog(self).present()"]
    else:
        for note in snippet.post_notes:
            print(note)

    return complete(args, created=[str(path) for path in files],
                    modified=[str(path) for path in modified], next_steps=steps,
                    data={"snippet": snippet.name, "template": template})
