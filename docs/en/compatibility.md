# Versions and project compatibility

Quickly tracks three independent versions in new projects' `quickly.json`.

- `generator_version` identifies the Quickly release that created the project.
- `schema_version` identifies the project metadata format.
- `template_version` identifies the revision of the template used at creation.

The application's own version is maintained separately in its
`pyproject.toml`. Updating Quickly does not update the application version,
license, or source files.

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

There is no automatic project upgrade command. Review changes manually and
commit or back up your project before applying them. A future migration tool
would need to preview changes and preserve user edits and license choices.
