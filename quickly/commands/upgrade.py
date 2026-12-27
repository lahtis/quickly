# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly upgrade: bring later template changes into an existing project."""

from ..errors import QuicklyError
from ..git import git, repository_root
from ..project import find_project_root, load_project
from ..results import complete, json_enabled
from ..upgrade_core import ADD, CONFLICT, DELETED, EXISTS, MERGE, UPDATE, apply_upgrade, plan_upgrade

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
    parser.add_argument("--dry-run", action="store_true", help="show the changes without writing files")
    parser.add_argument("--yes", action="store_true", help="upgrade without asking")
    parser.add_argument("--merge", action="store_true",
                        help="also write files with conflicts, marked for you to resolve")
    parser.add_argument("--diff", action="store_true", help="also show the changed lines")
    parser.set_defaults(func=run)


def require_saved_changes(root):
    """Git must hold the current state, so that every change can be reviewed and undone."""
    repository_root(root)
    if git(root, "status", "--porcelain", "--untracked-files=all").stdout.strip():
        raise QuicklyError("save your changes first, so that you can undo the upgrade: "
                           'quickly save "Before upgrade"')
    git(root, "rev-parse", "--verify", "HEAD")


def confirmed():
    try:
        answer = input("Make these changes? [y/N] ")
    except EOFError as error:
        raise QuicklyError("confirmation required; use --yes for noninteractive upgrades") from error
    return answer.strip().lower() in ("y", "yes")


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
    return {
        "template": plan.template, "old_revision": plan.old_revision, "new_revision": plan.new_revision,
        "changes": [{"path": change.path, "action": change.action, "reason": change.reason,
                     **({"diff": change.diff()} if diff else {})} for change in plan.changes],
    }


def run(args):
    root = find_project_root()
    project = load_project(root)
    plan = plan_upgrade(root, project)
    data = {**plan_data(plan, args.diff), "dry_run": args.dry_run}
    if not plan.changes:
        message = f"The project already uses the latest {plan.template} template (revision {plan.new_revision})."
        print(message)
        return complete(args, message=message, data=data)
    show_plan(plan, args.diff)
    if args.dry_run:
        return complete(args, data=data)

    conflicts = plan.select(CONFLICT)
    if conflicts and not args.merge:
        message = ("Nothing was changed. Use --merge to write the conflicts into the files, "
                   "or --dry-run --diff to see them.")
        print(message)
        return complete(args, exit_code=1, message=message, data=data)
    require_saved_changes(root)
    if not args.yes:
        if json_enabled(args):
            raise QuicklyError("confirmation required; use --yes or --dry-run with --json")
        if not confirmed():
            print("Upgrade cancelled.")
            return complete(args, message="Upgrade cancelled.", data=data)
        require_saved_changes(root)
    apply_upgrade(plan)

    steps = [f"Resolve the conflict in {change.path}" for change in conflicts]
    steps += ["quickly run" if (root / "src" / project["pkg"] / "__main__.py").is_file() else "Run your tests",
              'quickly save "Upgrade template"']
    print("Upgraded. Next steps:")
    for step in steps:
        print(f"  {step}")
    print("To undo the upgrade before saving: git stash -u")
    return complete(args, exit_code=1 if conflicts else 0,
                    message="Some files have conflicts to resolve." if conflicts else "",
                    created=[str(root / change.path) for change in plan.select(ADD)],
                    modified=[str(root / change.path) for change in plan.select(UPDATE, MERGE, CONFLICT)],
                    next_steps=steps, data=data)
