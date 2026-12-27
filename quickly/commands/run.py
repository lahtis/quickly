# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly run: start the project's app."""

import argparse
import os
import signal
import subprocess
import sys

from ..errors import QuicklyError
from ..project import find_project_root, load_project, package_dir, source_root
from ..results import complete, json_enabled


def register(subparsers):
    parser = subparsers.add_parser("run", help="run the app in the current project")
    parser.add_argument(
        "app_args",
        nargs=argparse.REMAINDER,
        help="arguments passed on to the app (put them after '--')",
    )
    parser.set_defaults(func=run)


def build_command(project, extra_args=()):
    """The command that starts the app: python3 -m <package> [args...]"""
    return [sys.executable, "-m", project["pkg"], *extra_args]


def app_environment(root, project):
    """Return the environment that lets Python find the project's package."""
    env = os.environ.copy()
    source = source_root(root, project)
    if source != root:
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(source) + (os.pathsep + existing if existing else "")
    return env


def check_program(root, project):
    """Explain why a library cannot be started, instead of Python's own error."""
    package = package_dir(root, project)
    if package.is_dir() and not (package / "__main__.py").is_file():
        hint = " Run its tests with: python3 -m unittest discover -s tests" if (root / "tests").is_dir() else ""
        raise QuicklyError(f"there is no program to start: {package.relative_to(root)}/__main__.py is missing.{hint}")


def run(args):
    root = find_project_root()
    project = load_project(root)
    check_program(root, project)
    # Only the first "--" is Quickly's own separator; later ones belong to the app.
    extra = args.app_args[1:] if args.app_args[:1] == ["--"] else args.app_args
    # Run from the project root so that 'python -m <pkg>' finds the package.
    options = {"stdout": sys.stderr} if json_enabled(args) else {}
    env = app_environment(root, project)
    process = subprocess.Popen(build_command(project, extra), cwd=root, env=env, **options)
    try:
        status = process.wait()
    except KeyboardInterrupt:
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        return complete(args, exit_code=130, message="Application interrupted.",
                        data={"application_exit_code": 130})
    return complete(args, exit_code=status if status >= 0 else 128 - status,
                    message="" if status == 0 else f"Application exited with status {status}.",
                    data={"application_exit_code": status})
