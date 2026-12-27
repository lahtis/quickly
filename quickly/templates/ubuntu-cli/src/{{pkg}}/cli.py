# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""The command-line interface: commands, options, and messages."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .core import count_text
# quickly:imports

PROGRAM = "$name"


def build_parser():
    parser = argparse.ArgumentParser(prog=PROGRAM, description="$description")
    parser.add_argument("--version", action="version", version=f"{PROGRAM} {__version__}")
    commands = parser.add_subparsers(metavar="COMMAND", required=True)

    count = commands.add_parser("count", help="count lines, words, and characters")
    count.add_argument("files", nargs="*", metavar="FILE", help="text file, or - for standard input (the default)")
    count.add_argument("--json", action="store_true", help="write the result as JSON")
    count.set_defaults(run=run_count)
    # quickly:commands

    return parser


def read_text(name):
    """Read a UTF-8 file, or standard input for the name "-"."""
    data = sys.stdin.buffer.read() if name == "-" else Path(name).read_bytes()
    return data.decode("utf-8")


def run_count(args):
    """Count every readable file. Return 1 if any of them failed."""
    results = []
    status = 0
    for name in args.files or ["-"]:
        try:
            text = read_text(name)
        except (OSError, UnicodeDecodeError) as error:
            reason = error.strerror if isinstance(error, OSError) else "not UTF-8 text"
            print(f"{PROGRAM}: {name}: {reason}", file=sys.stderr)
            status = 1
        else:
            results.append({"file": name, **asdict(count_text(text))})

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            print("{file}: lines {lines}, words {words}, characters {characters}".format(**result))
    return status


def main(argv=None):
    """Run the program and return its exit code."""
    args = build_parser().parse_args(argv)
    try:
        status = args.run(args)
        sys.stdout.flush()
        return status
    except BrokenPipeError:
        # The reader, such as head, stopped early. Avoid a second error at exit.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    except KeyboardInterrupt:
        return 130
