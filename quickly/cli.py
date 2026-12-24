# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line entry point. Each subcommand lives in quickly/commands/."""

import argparse
import sys

from . import __developer__, __version__
from .commands import add, design, edit, license, new, package, release, run, tutorial
from .errors import QuicklyError


def build_parser():
    parser = argparse.ArgumentParser(
        prog="quickly",
        description="Create GTK 4 Python apps quickly from templates.",
        epilog="Quickly is GPLv3. Generated projects are your own and may be licensed under any terms.",
    )
    parser.add_argument("--version", action="version", version=f"quickly {__version__}")
    parser.add_argument("--about", action="store_true", help="show version and developer")
    subparsers = parser.add_subparsers(dest="command", metavar="<command>")

    # To add a command: write quickly/commands/<name>.py with a register()
    # function and call it here.
    new.register(subparsers)
    run.register(subparsers)
    design.register(subparsers)
    edit.register(subparsers)
    add.register(subparsers)
    package.register(subparsers)
    release.register(subparsers)
    license.register(subparsers)
    tutorial.register(subparsers)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.about:
        print(f"quickly {__version__}\nDeveloper: {__developer__ or 'Unknown'}")
        return 0

    if not hasattr(args, "func"):
        parser.print_help()
        return 0

    try:
        return args.func(args) or 0
    except QuicklyError as error:
        print(f"quickly: error: {error}", file=sys.stderr)
        return 1
