# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly upgrade: bring later template changes into an existing project."""

from ..project import find_project_root, load_project
from ..results import complete
from ..upgrade_core import ADD, CONFLICT, DELETED, EXISTS, MERGE, UPDATE, plan_upgrade

LABELS = {
    UPDATE: ("Update", ""),
    MERGE: ("Merge", "keeps your changes"),
    ADD: ("Add", ""),
    CONFLICT: ("Conflict", ""),
    DELETED: ("Skip", "you deleted this file"),
    EXISTS: ("Skip", "new in the template, but your project has its own file"),
}


def register(subparsers):
    parser = subparsers.add_parser("upgrade", help="bring later template changes into the project")
    parser.add_argument("--dry-run", action="store_true", required=True, help="show the changes without writing files")
    parser.add_argument("--diff", action="store_true", help="also show the changed lines")
    parser.set_defaults(func=run)


def show_plan(plan, diff):
    print(f"Upgrade {plan.template} from revision {plan.old_revision} to {plan.new_revision}:")
    for action, (label, note) in LABELS.items():
        for change in plan.select(action):
            detail = change.reason or note
            print(f"  {label:<9}{change.path}{f'  ({detail})' if detail else ''}")
    if diff:
        for change in plan.writes:
            print(f"\n{change.diff()}", end="")


def plan_data(plan, diff):
    data = {
        "template": plan.template, "old_revision": plan.old_revision, "new_revision": plan.new_revision,
        "changes": [{"path": change.path, "action": change.action, "reason": change.reason,
                     **({"diff": change.diff()} if diff else {})} for change in plan.changes],
    }
    return data


def run(args):
    root = find_project_root()
    plan = plan_upgrade(root, load_project(root))
    data = {**plan_data(plan, args.diff), "dry_run": args.dry_run}
    if not plan.changes:
        message = f"The project already uses the latest {plan.template} template (revision {plan.new_revision})."
        print(message)
        return complete(args, message=message, data=data)
    show_plan(plan, args.diff)
    if args.dry_run:
        if plan.select(CONFLICT):
            print("Conflicts need your decision.")
        return complete(args, data=data)
