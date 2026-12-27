# SPDX-License-Identifier: GPL-3.0-or-later
"""quickly new <template> <name>: create a new project from a template."""

import shutil
import subprocess
from pathlib import Path

from ..errors import QuicklyError
from ..project import write_creation_metadata
from ..render import NAME_PATTERN, check_app_id, check_metadata, check_project_name, copy_tree, make_variables  # noqa: F401
from ..results import complete
from ..templates import discover_templates, resolve_template, template_defaults
from .license import LICENSE_FILES, holder_hint, license_text, mark_generated_files, set_project_license

GITIGNORE = "__pycache__/\n*.pyc\n*.egg-info/\nbuild/\ndist/\n.venv/\n.env\n.env.*\n!.env.example\n"
NO_LICENSE = "none"


def register(subparsers):
    parser = subparsers.add_parser("new", help="create a new project from a template")
    parser.add_argument("template", help="template name, e.g. ubuntu-application, ubuntu-cli, or python-library")
    parser.add_argument("name", help="project name, e.g. my-app")
    parser.add_argument("--dir", default=".", help="directory to create the project in (default: current)")
    parser.add_argument("--no-git", action="store_true", help="do not run 'git init'")
    parser.add_argument(
        "--license",
        choices=(NO_LICENSE, *LICENSE_FILES),
        default=NO_LICENSE,
        help="select a license for the generated project (default: none)",
    )
    parser.add_argument("--author", default="", help="project author name")
    parser.add_argument("--website", default="", help="project website URL")
    parser.add_argument("--app-id", default="",
                        help="application ID, e.g. com.example.MyApp (default: org.example.<Name>)")
    parser.add_argument("--description", default="", help="short project description")
    parser.set_defaults(func=run)


def available_templates():
    return sorted(discover_templates())


def create_project(template, name, parent_dir, use_git=True, license_identifier=None, *,
                   author="", website="", description="", app_id=""):
    """Create the project and return its path."""
    check_project_name(name)
    for value, what in ((author, "author"), (website, "website"), (description, "description")):
        check_metadata(value, what)
    if app_id:
        check_app_id(app_id)
    if license_identifier is not None:
        license_text(license_identifier)  # Validate before creating any files.

    template_root, metadata = resolve_template(template)
    template_dir = template_root / "templates" / template

    project_dir = Path(parent_dir) / name
    if project_dir.exists():
        raise QuicklyError(f"'{project_dir}' already exists")

    git = shutil.which("git") if use_git else None
    if use_git and not git:
        raise QuicklyError("git was not found. Install Git or use --no-git.")

    variables = make_variables(name)
    defaults = template_defaults(metadata, variables)
    variables.update({key: defaults[key] for key in ("description", "summary")})
    project_dir.mkdir(parents=True)
    if description.strip():
        variables["description"] = variables["summary"] = description.strip()
    if author:
        variables["author"] = author
    if website:
        variables["website"] = website
    if app_id:
        variables["app_id"] = app_id
    files = copy_tree(template_dir, project_dir, variables)
    write_creation_metadata(project_dir)
    # store metadata values rendered into quickly.json (already rendered) - ensure they exist
    from ..project import PROJECT_FILE
    import json as _json
    meta_path = project_dir / PROJECT_FILE
    if meta_path.is_file():
        meta = _json.loads(meta_path.read_text(encoding="utf-8"))
        meta.setdefault("app_id", variables["app_id"])
        meta.setdefault("author", variables["author"])
        meta.setdefault("website", variables["website"])
        meta.setdefault("description", variables["description"])
        meta_path.write_text(_json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if license_identifier is not None:
        set_project_license(project_dir, license_identifier)
        mark_generated_files(files, license_identifier)
    (project_dir / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    if use_git:
        try:
            result = subprocess.run(
                [git, "init", "-q"], cwd=project_dir, capture_output=True, text=True, check=False
            )
            if result.returncode:
                raise QuicklyError(
                    f"git init failed: {result.stderr.strip()}. Project files remain in {project_dir}."
                )
            result = subprocess.run(
                [git, "rev-parse", "--show-toplevel"], cwd=project_dir,
                capture_output=True, text=True, check=False,
            )
            if result.returncode or Path(result.stdout.strip()).resolve() != project_dir.resolve():
                raise QuicklyError(f"Git repository verification failed. Project files remain in {project_dir}.")
        except OSError as error:
            raise QuicklyError(f"cannot initialize Git: {error}. Project files remain in {project_dir}.") from error

    return project_dir


def run(args):
    project_dir = create_project(
        args.template, args.name, args.dir, use_git=not args.no_git,
        license_identifier=None if args.license == NO_LICENSE else args.license,
        author=getattr(args, "author", ""),
        website=getattr(args, "website", ""),
        description=getattr(args, "description", ""),
        app_id=getattr(args, "app_id", ""),
    )
    print(f"Created {project_dir}")
    print("Next steps:")
    print(f"  cd {project_dir}")
    commands = template_defaults(resolve_template(args.template)[1], make_variables(args.name))["next_steps"]
    width = max(map(len, commands)) + 2
    for command, comment in commands.items():
        print(f"  {command:<{width}} # {comment}")
    steps = [f"cd {project_dir}", *commands]
    hint = holder_hint(project_dir, args.license) if args.license != NO_LICENSE else None
    if hint:
        print(hint)
        steps.append(hint)
    return complete(args, created=[str(project_dir.resolve())], next_steps=[
        *steps,
    ])
