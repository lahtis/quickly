# SPDX-License-Identifier: GPL-3.0-or-later
"""Update and compile the translations of generated Quickly projects."""

import shutil
import subprocess
import sys
from pathlib import Path

from ..errors import QuicklyError
from ..i18n_core import apply_update, plan_update, project_languages
from ..project import find_project_root, load_project
from ..results import complete


def register(subparsers):
    parser = subparsers.add_parser("i18n", help="update and compile project translations")
    subs = parser.add_subparsers(dest="i18n_command", metavar="<command>")
    compile_parser = subs.add_parser("compile", help="compile .po files into .mo catalogs")
    compile_parser.add_argument("--lang", help="compile only this language code")
    compile_parser.add_argument("--dry-run", action="store_true", help="preview without writing files")
    compile_parser.set_defaults(func=run)
    update = subs.add_parser("update", help="collect texts from the sources into the .po files")
    update.add_argument("--lang", help="update only this language, or start it, for example fi")
    update.add_argument("--dry-run", action="store_true", help="preview without writing files")
    update.set_defaults(func=run_update)
    parser.set_defaults(func=run)


def compile_catalogs(root, project, language=None, dry_run=False):
    po_dir = root / "po"
    if not po_dir.is_dir():
        raise QuicklyError(f"no po/ directory found in {root}. Add a localization scaffold first.")
    domain = project["pkg"]
    languages = [language] if language else project_languages(root)
    if not languages:
        raise QuicklyError("no translation languages found. Add a language to po/LINGUAS or create po/<lang>.po.")
    msgfmt = shutil.which("msgfmt")
    if msgfmt is None:
        raise QuicklyError("msgfmt not found. Install gettext tools (for example: sudo apt install gettext).")

    planned = []
    for lang in languages:
        source = po_dir / f"{lang}.po"
        target = po_dir / "locale" / lang / "LC_MESSAGES" / f"{domain}.mo"
        if not source.is_file():
            raise QuicklyError(f"translation file not found: {source}")
        planned.append((lang, source, target))

    created = []
    for lang, source, target in planned:
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(
                [msgfmt, "-o", str(target), str(source)],
                capture_output=True, text=True, check=False,
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip()
                raise QuicklyError(f"msgfmt failed for {source.name}: {detail}")
        created.append(str(target))

    return {
        "domain": domain,
        "languages": [lang for lang, _, _ in planned],
        "compiled": created,
        "dry_run": dry_run,
    }


def run_update(args):
    root = find_project_root()
    plan = plan_update(root, load_project(root), args.lang)
    if not args.dry_run:
        apply_update(plan)
    for paths, verb, planned in ((plan.created, "Created", "create"), (plan.updated, "Updated", "update")):
        for path in paths:
            print(f"{f'Would {planned}' if args.dry_run else verb} {path.relative_to(root)}")
    if not plan.writes:
        print("The translation files are up to date.")
    for code, numbers in plan.statistics.items():
        print(f"{code}: {numbers['translated']} translated, {numbers['needs_review']} to review, "
              f"{numbers['untranslated']} untranslated")
    for warning in plan.warnings:
        print(f"Warning: {warning}", file=sys.stderr)
    created, updated = [str(path) for path in plan.created], [str(path) for path in plan.updated]
    data = {"domain": plan.domain, "languages": plan.languages,
            "statistics": plan.statistics, "warnings": plan.warnings, "dry_run": args.dry_run}
    if args.dry_run:
        return complete(args, data={**data, "planned_outputs": created, "planned_updates": updated})
    if not plan.languages:
        steps = ["quickly i18n update --lang CODE    # start a language, for example fi"]
    else:
        steps = [f"Translate the texts in po/{code}.po" for code, numbers in plan.statistics.items()
                 if numbers["needs_review"] or numbers["untranslated"]]
        steps.append("quickly i18n compile")
    print("Next steps:", *steps, sep="\n  ")
    return complete(args, created=created, modified=updated, data=data, next_steps=steps)


def run(args):
    if getattr(args, "i18n_command", None) != "compile":
        raise QuicklyError("usage: quickly i18n update|compile [--lang LANG] [--dry-run]")
    root = find_project_root()
    project = load_project(root)
    data = compile_catalogs(root, project, language=args.lang, dry_run=args.dry_run)
    if args.dry_run:
        for path in data["compiled"]:
            print(f"Would compile {Path(path).relative_to(root)}")
        return complete(args, message="Would compile translation catalogs.", data=data, next_steps=[
            "quickly i18n compile        # compile the catalogs",
        ])
    for path in data["compiled"]:
        print(f"Compiled {Path(path).relative_to(root)}")
    return complete(
        args,
        message="Compiled translation catalogs.",
        created=data["compiled"],
        data=data,
        next_steps=["quickly run      # run the app with local translations"],
    )
