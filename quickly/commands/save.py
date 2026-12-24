# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage and commit project changes using Git."""

from ..errors import QuicklyError
from ..git import git, repository_root
from ..project import find_project_root
from ..results import complete

IDENTITY_HINT = (
    'Git identity is not configured. Set it with:\n'
    '  git config --global user.name "Your Name"\n'
    '  git config --global user.email "you@example.com"\n'
    'Replace the example values with your own, or omit --global for this repository.'
)


def register(subparsers):
    parser = subparsers.add_parser("save", help="stage and commit project changes")
    parser.add_argument("message", help="commit message")
    parser.set_defaults(func=run)


def run(args):
    if not args.message.strip():
        raise QuicklyError("a nonempty commit message is required")
    root = find_project_root()
    repository_root(root)
    staged = git(root, "add", "-A", check=False)
    if staged.returncode:
        raise QuicklyError(f"git add -A failed: {staged.stderr.strip() or staged.stdout.strip()}")
    difference = git(root, "diff", "--cached", "--quiet", "--exit-code", check=False)
    if difference.returncode == 0:
        print("Nothing to commit.")
        return complete(args, message="Nothing to commit.", data={"saved": False, "commit": None})
    if difference.returncode != 1:
        raise QuicklyError(f"cannot inspect staged changes: {difference.stderr.strip()}. Staged changes may remain.")
    result = git(root, "commit", "-m", args.message, check=False)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        identity = any(git(root, "var", variable, check=False).returncode
                       for variable in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"))
        hint = f"\n{IDENTITY_HINT}" if identity else ""
        raise QuicklyError(f"git commit failed: {detail}\nStaged changes may remain.{hint}")
    commit = git(root, "rev-parse", "--verify", "HEAD").stdout.strip()
    print(result.stdout.strip())
    return complete(args, message="Commit created.", data={"saved": True, "commit": commit})
