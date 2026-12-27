# SPDX-License-Identifier: GPL-3.0-or-later
"""Add a snippet (window, about, etc.) to the current project."""

import contextlib
import io

from ..errors import QuicklyError
from ..project import find_project_root, load_project
from ..results import complete
from ..snippets_core import (  # noqa: F401
    add_piece, apply_snippet, describe_snippet, discover_snippets, make_item_variables, plan_snippet,
    snippet_operations, snippet_vars,
)


def register(subparsers):
    parser = subparsers.add_parser("add", help="add a window (or other piece) to the project", add_help=False)
    parser.add_argument("kind", nargs="?", help="what to add (or use --list)")
    parser.add_argument("item", nargs="?", help="name of the new piece, e.g. settings")
    parser.add_argument("--list", action="store_true", help="list available snippets")
    parser.add_argument("--dry-run", action="store_true", help="show the changes without writing files")
    parser.add_argument("--no-wire", action="store_true",
                        help="do not change existing source files; show how to connect the piece")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", dest="values",
                        help="set a value of the snippet; 'quickly add KIND --help' lists them")
    parser.add_argument("-h", "--help", action="store_true", dest="show_help",
                        help="show this message, or the files and usage of KIND")
    parser.set_defaults(func=run, format_help=parser.format_help)


def available_kinds(template):
    return [snippet.name for snippet in discover_snippets(template)]


def parse_values(pairs):
    values = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator:
            raise QuicklyError(f"use --set NAME=VALUE, not '{pair}'")
        values[name] = value
    return values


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

    plan = plan_snippet(root, project, args.kind, args.item, values=parse_values(args.values), wire=not args.no_wire)
    snippet, v, files, modified = plan.snippet, plan.variables, plan.created, list(plan.updates)
    if args.dry_run:
        return show_plan(args, root, plan)
    if plan.problem(root):
        raise QuicklyError(plan.problem(root))
    apply_snippet(plan)

    for path in files:
        print(f"Created {path.relative_to(root)}")
    for path in modified:
        print(f"Updated {path.relative_to(root)}")

    usage, notes, wired_notes = snippet.notes_for(v)
    if plan.wired:
        usage, notes = [], [*wired_notes, *notes]
    elif plan.wiring_problem:
        print(f"Not connected automatically: {plan.wiring_problem}.")
    print_guidance(usage, notes)
    return complete(args, created=[str(path) for path in files], modified=[str(path) for path in modified],
                    next_steps=[*usage, *notes], data={"snippet": snippet.name, "template": template,
                                                       "wired": plan.wired, "wiring_problem": plan.wiring_problem})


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
    if plan.conflicts:
        print("Nothing would be changed because of the conflicts.")
    elif problem:
        print(f"Nothing to do: {problem}.")
    elif plan.wiring_problem:
        print(f"Would not connect it automatically: {plan.wiring_problem}.")
    return complete(args, exit_code=1 if problem else 0, message=problem, data={
        "snippet": plan.snippet.name, "template": plan.snippet.template, "dry_run": True,
        "planned_outputs": [str(path) for path in plan.created],
        "planned_updates": [str(path) for path in plan.updates],
        "skipped": [str(path) for path in plan.skipped],
        "conflicts": [str(path) for path in plan.conflicts],
        "wired": plan.wired, "wiring_problem": plan.wiring_problem})


def print_guidance(usage, notes):
    if usage:
        print("To use it:")
        for line in usage:
            print(f"  {line}")
    for note in notes:
        print(note)


def show_snippet_help(args, root, project):
    snippet, files, variables = describe_snippet(root, project, args.kind, args.item)
    usage, notes, _ = snippet.notes_for(variables)
    updates = list(dict.fromkeys(
        operation.path.as_posix() for operation in snippet_operations(root, project, snippet, variables)))
    values = {name: options.get("description", "") for name, options in snippet_vars(snippet).items()}
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        print(f"usage: quickly add {snippet.name}{' NAME' if '<name>' in variables.values() or args.item else ''} "
              f"[--dry-run]{' [--no-wire]' if updates else ''}{' [--set NAME=VALUE]' if values else ''}\n")
        if snippet.description:
            print(snippet.description + "\n")
        for title, lines in (
                ("Creates:", files), ("Connects itself in:", updates),
                ("Values for --set:", [f"{name}  {text} (now: {variables[name]})" for name, text in values.items()])):
            if lines:
                print(title)
                for line in lines:
                    print(f"  {line}")
        if updates and usage:
            print("If Quickly cannot connect it, or with --no-wire:")
        print_guidance(usage, notes)
    print(text.getvalue(), end="")
    return complete(args, message=text.getvalue().rstrip(), data={
        "snippet": snippet.name, "description": snippet.description, "files": files, "updates": updates,
        "values": values, "usage": usage, "notes": notes})
