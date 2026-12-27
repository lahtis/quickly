# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""The $item_name command."""


def register(commands):
    """Add the command to the parser. Called from build_parser() in cli.py."""
    parser = commands.add_parser("$item_name", help="greet someone")
    parser.add_argument("name", nargs="?", default="world", metavar="NAME", help="who to greet (default: world)")
    parser.add_argument("--upper", action="store_true", help="use capital letters")
    parser.set_defaults(run=run)


def run(args):
    """Do the work and return the exit code: 0 for success."""
    text = f"Hello, {args.name}!"
    print(text.upper() if args.upper else text)
    return 0
