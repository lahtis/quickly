# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line entry point. Each subcommand lives in quickly/commands/."""

import argparse
import contextlib
import io
import json
import sys

from . import __developer__, __version__
from .commands import add, design, edit, i18n, license, new, package, release, run, save, share, snippet, tutorial, upgrade
from .errors import QuicklyError
from .results import CommandResult


def build_parser():
    parser = argparse.ArgumentParser(
        prog="quickly",
        description="Create Python applications, command-line programs, and libraries from templates.",
        epilog="Quickly is GPLv3. Generated projects are your own and may be licensed under any terms.",
    )
    parser.add_argument("--version", action="store_true", help="show the Quickly version")
    parser.add_argument("--about", action="store_true", help="show version and developer")
    parser.add_argument("--json", action="store_true", help="write a structured JSON result")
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
    save.register(subparsers)
    share.register(subparsers)
    license.register(subparsers)
    i18n.register(subparsers)
    snippet.register(subparsers)
    upgrade.register(subparsers)
    tutorial.register(subparsers)

    for subparser in subparsers.choices.values():
        subparser.add_argument("--json", action="store_true", help="write a structured JSON result")

    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # Arguments after -- belong to the application, including any --json flag.
    boundary = argv.index("--") if "--" in argv else len(argv)
    json_mode = "--json" in argv[:boundary]
    if json_mode:
        argv = [arg for arg in argv[:boundary] if arg != "--json"] + argv[boundary:]
    parser = build_parser()
    if json_mode:
        output, diagnostics = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(diagnostics):
                args = parser.parse_args(argv)
        except SystemExit as error:
            message = (output.getvalue() if error.code == 0 else diagnostics.getvalue()).strip()
            emit_json(CommandResult(error.code or 0, message=message))
            return error.code or 0
    else:
        args = parser.parse_args(argv)
    args.json = json_mode

    if args.version or args.about:
        if json_mode:
            data = {"version": __version__}
            if args.about:
                data["developer"] = __developer__ or None
            emit_json(CommandResult(data=data))
        elif args.about:
            print(f"quickly {__version__}\nDeveloper: {__developer__ or 'Unknown'}")
        else:
            print(f"quickly {__version__}")
        return 0

    if not hasattr(args, "func"):
        if json_mode:
            emit_json(CommandResult(message=parser.format_help()))
        else:
            parser.print_help()
        return 0

    try:
        if json_mode:
            # Command implementations may print human-readable progress.
            with contextlib.redirect_stdout(io.StringIO()):
                result = args.func(args)
            if not isinstance(result, CommandResult):
                result = CommandResult(result or 0)
            emit_json(result)
            return result.exit_code
        return args.func(args) or 0
    except KeyboardInterrupt:
        if json_mode:
            emit_json(CommandResult(130, message="Interrupted."))
        else:
            print("quickly: error: Interrupted.", file=sys.stderr)
        return 130
    except (QuicklyError, OSError) as error:
        if json_mode:
            emit_json(CommandResult(1, message=str(error)))
        else:
            print(f"quickly: error: {error}", file=sys.stderr)
        return 1


def emit_json(result):
    print(json.dumps(result.as_dict(), ensure_ascii=False))
