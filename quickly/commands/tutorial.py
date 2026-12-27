# SPDX-License-Identifier: GPL-3.0-or-later
"""Guide a user through creating and exploring a Quickly project."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from ..errors import QuicklyError
from ..project import load_project, package_dir
from ..render import check_name
from ..results import json_enabled
from .license import LICENSE_FILES, license_text
from .new import NO_LICENSE, create_project
from .run import app_environment, build_command

TUTORIAL_TEMPLATE = "ubuntu-application"
DEFAULT_NAME = "tutorial-app"


def register(subparsers):
    parser = subparsers.add_parser("tutorial", help="learn by creating a sample application")
    parser.add_argument("--dir", type=Path, help="parent directory for the tutorial project")
    parser.add_argument("--name", help=f"project name (default: {DEFAULT_NAME})")
    parser.add_argument(
        "--license", choices=(NO_LICENSE, *LICENSE_FILES),
        help="project license (default: ask, with none as the default)",
    )
    parser.set_defaults(func=run)


def ask_name():
    while True:
        name = input(f"Project name [{DEFAULT_NAME}]: ").strip() or DEFAULT_NAME
        try:
            check_name(name, "project name")
            return name
        except QuicklyError as error:
            print(error)


def ask_license():
    print("Choose a project license.")
    print("Available licenses: " + ", ".join((NO_LICENSE, *LICENSE_FILES)))
    while True:
        identifier = input(f"License [{NO_LICENSE}]: ").strip() or NO_LICENSE
        if identifier == NO_LICENSE:
            return None
        try:
            license_text(identifier)
            return identifier
        except QuicklyError as error:
            print(error)


def copy_project(project, destination):
    """Copy the project without overwriting files or copying into itself."""
    parent = Path(destination).expanduser().resolve()
    target = parent / project.name
    if not parent.is_dir():
        raise QuicklyError(f"destination directory does not exist: {parent}")
    if target.exists() or target == project or project in target.parents:
        raise QuicklyError(f"cannot copy the project to {target}")
    try:
        shutil.copytree(project, target)
    except OSError as error:
        raise QuicklyError(f"could not copy the project: {error}") from error
    return target


def show_step(step, project, package):
    """Describe one tutorial step using the generated project's paths."""
    print(f"\nStep {step + 1} of 4")
    if step == 0:
        print(f"Your project is in {project}.")
        print(f"{package}/app.py starts the application. {package}/window.py manages the window.")
        print(f"{package}/ui/main.ui contains the GTK interface. README.md describes the project.")
    elif step == 1:
        print(f"Open {package}/window.py and change the text in self.set_title(...).")
        print(f"You can also edit the label in {package}/ui/main.ui.")
        print("Save your changes in your editor before continuing.")
    elif step == 2:
        print("Run the application to see your changes. Press r to start it.")
        print("Close the application window to return to the tutorial.")
        print("GTK 4 and Python's gi module must be installed to run the application.")
    else:
        print("You have reached the end of the tutorial.")
        print("From the project directory, use quickly run, quickly design, or quickly add window NAME.")
        print("Use quickly license SPDX to select a license later if you left it unset.")


def run(args):
    if json_enabled(args):
        raise QuicklyError("tutorial does not support --json in interactive mode")
    project = None
    try:
        print("Welcome to the Quickly tutorial.")
        print("We will create a GTK application and explore its source and interface.")
        print("Generated projects may use your chosen terms, including proprietary terms.")
        print("Quickly's GPL does not select a license for your project.")
        if args.dir is None:
            location = input("Parent directory [temporary]: ").strip()
        else:
            location = str(args.dir)
        name = args.name if args.name is not None else ask_name()
        if args.license is None:
            identifier = ask_license()
        else:
            identifier = None if args.license == NO_LICENSE else args.license
        check_name(name, "project name")
        parent = Path(location).expanduser().resolve() if location else Path(
            tempfile.mkdtemp(prefix="quickly-tutorial-")
        ).resolve()
        project = create_project(TUTORIAL_TEMPLATE, name, parent, use_git=False,
                                 license_identifier=identifier).resolve()
        settings = load_project(project)
        package = package_dir(project, settings).relative_to(project)
        step = 0
        while True:
            show_step(step, project, package)
            print("Enter: continue, b: back, c: copy project, q: quit" + (", r: run" if step == 2 else ""))
            action = input("> ").strip().lower()
            if action == "q":
                break
            if action == "b":
                step = max(0, step - 1)
            elif action == "c":
                destination = input("Existing destination directory: ").strip()
                if destination:
                    try:
                        print(f"Copied project to {copy_project(project, destination)}")
                    except QuicklyError as error:
                        print(error)
            elif action == "r" and step == 2:
                try:
                    status = subprocess.call(build_command(settings), cwd=project,
                                             env=app_environment(project, settings))
                    if status:
                        print(f"Application exited with status {status}.")
                except OSError as error:
                    print(f"Could not start the application: {error}")
            elif action == "":
                if step == 3:
                    break
                step += 1
            else:
                print("Choose one of the actions shown above.")
    except (EOFError, KeyboardInterrupt):
        print("\nTutorial ended.")
    finally:
        if project is not None:
            print(f"Project kept at {project}")
    return 0
