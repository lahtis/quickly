# Versions and project compatibility

Quickly tracks three independent versions in new projects' `quickly.json`.

- `generator_version` identifies the Quickly release that created the project.
- `schema_version` identifies the project metadata format.
- `template_version` identifies the revision of the template used at creation or in the
  latest upgrade.

The application's own version is maintained separately in its
`pyproject.toml`. Updating Quickly does not update the application version,
license, or source files. To update the files, use [`quickly upgrade`](#upgrade-a-project).

## Older projects

Projects without these version fields remain readable using the existing
metadata fields. Quickly does not add version fields or migrate files when
reading them. Commands may still require files or configuration appropriate to
the feature being used.

Quickly commands that only read project metadata do not rewrite `quickly.json`.
Commands that intentionally update project metadata (such as `quickly license`)
change only the fields they own and do not add schema/template/generator
version fields to legacy projects.

## Package name

`pkg` in `quickly.json` must be a Python package name. Quickly rejects paths such
as `../other`, and `quickly add` refuses to write outside the project, also when a
symlink leads there. This protects you when you work in a cloned project.

## Project layout

New projects place the Python package under `src/<package>/`. Older flat-layout
projects that keep the package directly in the project root remain supported.
Quickly detects the package location automatically.

When a project declares a newer metadata schema or a newer revision of a
bundled template than the installed Quickly supports, commands that read the
project metadata report an error. Update Quickly to a compatible release
before retrying. Unknown templates cannot be checked against a bundled
revision. The generator version is informational and does not by itself block
access.

## Upgrade a project

`quickly upgrade` brings later template fixes into a project and keeps your changes:

```sh
quickly upgrade --dry-run          # show what would change
quickly upgrade --dry-run --diff   # also show the changed lines
quickly upgrade                    # show the plan and ask before writing
```

Quickly compares each file with the original and the current template:

| Situation | Result |
| --- | --- |
| You have not changed the file | It is updated |
| You and the template changed different places | The changes are merged |
| You and the template changed the same lines | Conflict: nothing is written |
| You deleted the file | It stays deleted |
| The template has a new file | It is added unless you have a file with that name |

With `--merge`, Quickly also writes the files with conflicts. They contain both
versions between Git's `<<<<<<<` and `>>>>>>>` markers for you to resolve, and the
command returns exit code 1. A merge that would break a Python, UI, JSON, or TOML file
is treated as a conflict too.

The project must be in Git without unsaved changes. Run `quickly save "Before upgrade"`
first. Quickly does not commit the result, so you can review it with `git diff`, test
the application, and run `quickly save`. To undo the upgrade before saving, run
`git stash -u`. If writing fails, Quickly restores every file.

`--yes` skips the question. With `--json`, pass `--yes` or `--dry-run`.

The upgrade never changes `LICENSE`, `CHANGELOG.md`, `.gitignore`, translations in
`po/`, or files you added, and it keeps the application's version, ID, and license. In
`quickly.json` it changes only `template_version`. For an older project you may also
want to:

- run `quickly license ID` again to write the license in the current format
- add `.env` and `.env.*` to `.gitignore`, as new projects have.

Limits:

- `ubuntu-application` projects from template revisions 1 and 2, and projects without
  a revision, cannot be upgraded. Their source code is outside `src/`.
- Projects from custom templates cannot be upgraded, because Quickly does not have the
  earlier versions of those templates.
- Revision 4 had several contents. Quickly picks the one closest to your project. If
  that is slightly wrong, a fix may be missing or a conflict may be needless, but your
  changes are not overwritten.
