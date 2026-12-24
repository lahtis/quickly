"""Command line entry point. Each subcommand lives in quickly/commands/."""

import argparse
import sys

from . import __version__
from .commands import add, design, license, new, package, run
from .errors import QuicklyError


def build_parser():
    parser = argparse.ArgumentParser(
        prog="quickly",
        description="Create GTK 4 Python apps quickly from templates.",
    )
    parser.add_argument("--version", action="version", version=f"quickly {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="<command>")

    # To add a command: write quickly/commands/<name>.py with a register()
    # function and call it here.
    new.register(subparsers)
    run.register(subparsers)
    design.register(subparsers)
    add.register(subparsers)
    package.register(subparsers)
    license.register(subparsers)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if not hasattr(args, "func"):
        parser.print_help()
        return 0

    try:
        return args.func(args) or 0
    except QuicklyError as error:
        print(f"quickly: error: {error}", file=sys.stderr)
        return 1
