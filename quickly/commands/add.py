# SPDX-License-Identifier: GPL-3.0-or-later
"""Add a snippet (window, about, etc.) to the current project."""

import contextlib
import io

from ..errors import QuicklyError
from ..project import find_project_root, load_project
from ..results import complete
from ..snippets_core import (  # noqa: F401
    add_piece, apply_snippet, describe_snippet, discover_snippets, make_item_variables, plan_snippet,
)


def register(subparsers):
    parser = subparsers.add_parser("add", help="add a window (or other piece) to the project", add_help=False)
    parser.add_argument("kind", nargs="?", help="what to add (or use --list)")
    parser.add_argument("item", nargs="?", help="name of the new piece, e.g. settings")
    parser.add_argument("--list", action="store_true", help="list available snippets")
    parser.add_argument("--dry-run", action="store_true", help="show the changes without writing files")
    parser.add_argument("-h", "--help", action="store_true", dest="show_help",
                        help="show this message, or the files and usage of KIND")
    parser.set_defaults(func=run, format_help=parser.format_help)


def available_kinds(template):
    return [snippet.name for snippet in discover_snippets(template)]


def run(args):
    if args.show_help and args.kind is None:
        print(args.format_help(), end="")
        return complete(args, message=args.format_help().rstrip())
    root = find_project_root()
    project = load_project(root)
    if args.show_help:
        return show_snippet_help(args, root, project)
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
        return show_plan(args, root, plan)
    if plan.conflicts:
        raise QuicklyError(plan.problem(root))
    apply_snippet(plan)

    for path in files:
        print(f"Created {path.relative_to(root)}")
    for path in modified:
        print(f"Updated {path.relative_to(root)}")

    usage, notes = snippet.notes_for(v)
    print_guidance(usage, notes)
    return complete(args, created=[str(path) for path in files], modified=[str(path) for path in modified],
                    next_steps=[*usage, *notes], data={"snippet": snippet.name, "template": template})


def show_plan(args, root, plan):
    """Show everything the addition would do. Return an error when it cannot be done."""
    for path in plan.created:
        print(f"Would create {path.relative_to(root)}")
    for path in plan.updates:
        print(f"Would update {path.relative_to(root)}")
    for path, reason in plan.skipped.items():
        print(f"Would skip {path.relative_to(root)} ({reason})")
    for path in plan.conflicts:
        print(f"Conflict: {path.relative_to(root)} already exists")
    problem = plan.problem(root)
    if problem:
        print("Nothing would be changed because of the conflicts.")
    return complete(args, exit_code=1 if problem else 0, message=problem, data={
        "snippet": plan.snippet.name, "template": plan.snippet.template, "dry_run": True,
        "planned_outputs": [str(path) for path in plan.created],
        "planned_updates": [str(path) for path in plan.updates],
        "skipped": [str(path) for path in plan.skipped],
        "conflicts": [str(path) for path in plan.conflicts]})


def print_guidance(usage, notes):
    if usage:
        print("To use it:")
        for line in usage:
            print(f"  {line}")
    for note in notes:
        print(note)


def show_snippet_help(args, root, project):
    snippet, files, variables = describe_snippet(root, project, args.kind, args.item)
    usage, notes = snippet.notes_for(variables)
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        print(f"usage: quickly add {snippet.name}{' NAME' if '<name>' in variables.values() or args.item else ''} "
              "[--dry-run]\n")
        if snippet.description:
            print(snippet.description + "\n")
        print("Creates:")
        for path in files:
            print(f"  {path}")
        print_guidance(usage, notes)
    print(text.getvalue(), end="")
    return complete(args, message=text.getvalue().rstrip(), data={
        "snippet": snippet.name, "description": snippet.description, "files": files, "usage": usage, "notes": notes})
