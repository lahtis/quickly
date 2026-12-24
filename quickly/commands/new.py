"""quickly new <template> <name>: create a new project from a template."""

import shutil
import subprocess
import json
from pathlib import Path

from ..errors import QuicklyError
from ..render import NAME_PATTERN, check_name, copy_tree, make_variables  # noqa: F401
from .license import DEFAULT_LICENSE, LICENSE_DESCRIPTIONS, LICENSE_FILES, license_text

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

GITIGNORE = "__pycache__/\n*.pyc\n*.egg-info/\nbuild/\ndist/\n.venv/\n"


def register(subparsers):
    parser = subparsers.add_parser("new", help="create a new project from a template")
    parser.add_argument("template", help="template name, e.g. ubuntu-application")
    parser.add_argument("name", help="project name, e.g. my-app")
    parser.add_argument(
        "--dir", default=".", help="directory to create the project in (default: current)"
    )
    parser.add_argument("--no-git", action="store_true", help="do not run 'git init'")
    parser.add_argument(
        "--license",
        choices=LICENSE_FILES,
        default=DEFAULT_LICENSE,
        help=f"project license (default: {DEFAULT_LICENSE})",
    )
    parser.set_defaults(func=run)


def available_templates():
    if not TEMPLATES_DIR.is_dir():
        return []
    return sorted(p.name for p in TEMPLATES_DIR.iterdir() if p.is_dir())


def create_project(
    template, name, parent_dir, use_git=True, license_identifier=DEFAULT_LICENSE
):
    """Create the project and return its path."""
    check_name(name, "project name")

    template_dir = TEMPLATES_DIR / template
    if not template_dir.is_dir():
        names = ", ".join(available_templates()) or "(none)"
        raise QuicklyError(f"unknown template '{template}'. Available: {names}")

    project_dir = Path(parent_dir) / name
    if project_dir.exists():
        raise QuicklyError(f"'{project_dir}' already exists")

    project_dir.mkdir(parents=True)
    variables = make_variables(name)
    variables["license"] = license_identifier
    variables["license_description"] = LICENSE_DESCRIPTIONS[license_identifier]
    copy_tree(template_dir, project_dir, variables)
    (project_dir / "LICENSE").write_text(license_text(license_identifier), encoding="utf-8")
    project_file = project_dir / "quickly.json"
    project = json.loads(project_file.read_text(encoding="utf-8"))
    project["license"] = license_identifier
    project_file.write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8")
    (project_dir / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    if use_git and shutil.which("git"):
        subprocess.run(["git", "init", "-q"], cwd=project_dir, check=False)

    return project_dir


def run(args):
    project_dir = create_project(
        args.template, args.name, args.dir, use_git=not args.no_git,
        license_identifier=args.license,
    )
    print(f"Created {project_dir}")
    print("Next steps:")
    print(f"  cd {project_dir}")
    print("  quickly run      # start the app")
    print("  quickly design   # edit the user interface in Cambalache")
