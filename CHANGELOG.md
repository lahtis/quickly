# Changelog

All notable changes to Quickly are recorded here.

## Unreleased

### Fixed

- Skip the test of gettext's warnings when gettext is not installed, as in the Python CI jobs.

## 1.1.0 - 2026-12-28

### Added

- Add Phase 22 plan for expanded snippet/template catalog and `quickly upgrade`.
- Add `quickly snippet list` and `quickly add --list` for snippet discovery, backed by manifest-driven snippet metadata.
- Improve the built-in About dialog template/snippet with useful GTK4 defaults and safe metadata placeholders.
- Improve the built-in window snippet UI with margins and a usable placeholder layout.
- Store and render project author/website/description metadata for templates and snippets.
- Harden existing ubuntu-application template and window/about snippets with safe UI loading checks and smoke tests.
- Skip in-process i18n missing-source test when `msgfmt` is unavailable.
- Add `quickly new --app-id` to choose the application ID, and store it in `quickly.json`.
- Add a CI test that starts a generated application in GTK with Finnish translations.
- Add tests for the `quickly snippet` command.
- Limit doctracker to code search and checks in the contributor instructions.
- Add `quickly add --dry-run` to preview an addition. A failed addition is now undone
  completely instead of leaving some of its files behind.
- Add `quickly add KIND --help` with the files and usage of each snippet. Custom snippets
  can define `usage` and `post_notes` in `snippet.json`.
- Add the `preferences` snippet: a settings window whose choices are saved as JSON in the
  user's configuration directory.
- Add the `test` snippet: a first `tests/test_app.py` that checks UI files and imports.
- Add the `open-link` snippet: a helper that opens web and email links.
- Add the `dialog` snippet, which asks for a line of text, and the `module` snippet for
  application logic without GTK.
- Mark the snippet catalog phase complete in the development plan.
- Add the `ubuntu-cli` template plan.
- Let `quickly package`, `release`, and `share ppa` build command-line programs that use
  `[project.scripts]`.
- Add the `ubuntu-cli` template for command-line programs that need only Python.
- Let each template define its default description and next steps with `_quickly_defaults`
  in its `quickly.json`.
- Add the `command` and `module` snippets for `ubuntu-cli` projects, and the `$item_name`
  variable, such as `say-hello`, for all snippets.
- Explain in `quickly design` that a command-line project has no user interface instead of
  opening Cambalache.
- Check in CI that an installed `ubuntu-cli` program works without GTK.
- Add the `python-library` template plan.
- Let `quickly package`, `release`, and `share ppa` build Python libraries that set
  `library = true` in `[tool.quickly.debian]`. The package is named `python3-<package>`.
- Add the `python-library` template for libraries that other Python programs import.
- Explain in `quickly run` when a project has no program to start.
- Add the `module` and `test` snippets for `python-library` projects.
- Check in CI that a `python-library` project works from its `.deb` package and with pip,
  and update the Finnish plan.
- Add the `quickly upgrade` plan.
- Store earlier contents of the bundled templates and require a new revision for every
  template change. `ubuntu-application` is now revision 5.
- Add `quickly upgrade --dry-run` to show what a newer template would change in a project.
  `--diff` also shows the changed lines.
- Add `quickly upgrade` to merge template changes into a project after confirmation. It
  requires a clean Git state, keeps the user's changes, and restores everything if it
  fails. `--merge` writes conflicts into the files.
- Add `quickly upgrade` to the guides, the manual page, and the CI checks.
- Mark Phase 22 complete in the development plans and leave out the `ubuntu-touch` template.
- Snippets can connect themselves to the application: `snippet.json` supports `operations`
  that insert lines at markers such as `# quickly:startup`, `requires` for files that must
  exist, and `vars` for values given with `quickly add --set NAME=VALUE`. If a marker is
  missing, nothing existing is changed and the instructions are shown. `--no-wire` always
  shows them.
- Add the markers to the bundled templates: `ubuntu-application` revision 6, and `ubuntu-cli`
  and `python-library` revision 2. `quickly upgrade` adds them to existing projects.
- `quickly add` connects `window`, `dialog`, and `preferences` to the application's menu,
  `command` to the commands of `ubuntu-cli`, and `module` to the public names of
  `python-library`.
- Add the `treeview` snippet, a window with a sortable and searchable table, and the
  `help-guide` snippet, help pages that open in Yelp with F1.
- Add the `desktop-entry` snippet, which describes the application better in its `.desktop`
  file, the `autostart` snippet, a menu item that starts the application at login, and the
  `indicator` snippet, a panel icon with a menu.
- Document automatic connection and the new snippets in the guides and all manual pages, and
  run them in CI.
- List the snippets of each template in the manual pages and document every command option. A
  test checks that the manual page and command guides cover all of them.
- Describe PPA installation in the installation guide and the new features in the README.
- Add the `quickly i18n update` plan.
- Add `quickly i18n update`, which collects the translatable texts of the sources into the
  translation files, starts new languages with `--lang`, and shows how much is translated.
- Describe `quickly i18n update` in the guides, manual pages, and CI, and recommend the
  `gettext` package in Quickly's Debian package.
- Describe version numbers, changelog headings, release tags, PPA series, and merging in the
  contributor instructions.
- Move the release texts from `docs/` to the release directories in `dist/debian/`.

### Fixed

- Fix the tutorial run step for `src/` layout projects and show the correct
  source file paths.
- Bind the gettext domain for GtkBuilder so translated `.ui` strings appear in
  source runs of newly generated projects.
- Escape project metadata in generated Python, JSON, TOML, and XML files so quotes
  and `&` in `--author`, `--website`, or `--description` no longer break projects,
  and reject control characters before creating files.
- Fill in the year and project author in generated MIT, ISC, and BSD-2-Clause
  `LICENSE` files, and print a reminder when no author is set.
- Use a generic BSD-3-Clause text with the project's copyright holder instead of
  the system copy that names the University of California.
- Write an SPDX `license` string to generated `pyproject.toml` files and drop the
  deprecated license table from Quickly's own metadata.
- Reject package names in `quickly.json` that are not Python package names, and
  refuse `quickly add` targets that would be written outside the project.
- Reject project names that cannot work: single letters, Python reserved words, and
  names that hide a Python module, such as `signal` or `gi`.
- Continue a `quickly share ppa` run that failed for some Ubuntu series: uploaded
  series are skipped and the failed attempt is moved aside.
- Make windows and About dialogs from `quickly add` translatable: use the project's
  gettext domain and list the new files in `po/POTFILES.in`.
- Report invalid UTF-8 in `quickly.json` as a normal error, also with `--json`.
- Pass every `--` after the first one to the application in `quickly run`.
- Ignore `.env` files in the generated `.gitignore` so `quickly save` does not commit them.
- Use `--description` as the package description in the generated `pyproject.toml`.
- Date files in PPA source packages by the released commit instead of 1970. Increment
  the application version if an earlier Quickly already uploaded the same version.
- Correct the localization guide about `quickly i18n compile`, list `i18n` and
  `snippet` in the README, and mark the next phase in the development plan.
- Correct the development plans: list deferred items, mention the finished `quickly upgrade`
  in Phase 10, restore the Phase 20 text to its own section, and add the Phase 22.1
  decisions to the Finnish plan.
- Update the seven translated manual pages with the new templates and snippets,
  `new --app-id`, `add --dry-run`, and `upgrade`. A test now checks that translated pages
  cover the same commands and options as the English page.
- Reopen Phase 22 in the development plans: Phase 22.4 adds automatic wiring, a complete
  preview, and the `treeview`, `help-guide`, `desktop-entry`, `autostart`, and `indicator`
  snippets.
- `quickly add --dry-run` lists every file to create, update, or skip and every conflict,
  instead of stopping at the first problem. Test the catalog, failures, and rollback of
  `quickly add` in JSON mode too.
- Run the upgrade check in CI before adding snippets, since connected snippets change the
  same lines as the simulated upgrade, and mark Phase 22 complete.
- Drop the optional SHL localization phase from the development plans.
- Add Linux Mint and LMDE to the installation instructions.
- Support building Quickly for Ubuntu 22.04 (Jammy), so that the PPA can serve Linux Mint 21.
  A small `setup.py` passes the `pyproject.toml` metadata to its older setuptools, and CI
  builds and installs the package there.
- Hide gettext's warning about its own copy of the GTK rules in `quickly i18n update`.
- List all four PPA series, `jammy`, `noble`, `resolute`, and `stonking`, in the release guide.

## 1.0.1 - 2026-12-27

### Fixed

- Make package JSON tests independent of global Git maintainer config so PPA/clean builds do not fail.

## 1.0.0 - 2026-12-27

### Added

- Add Phase 18 plan for 1.0 readiness hardening (contract lock, subprocess
  safety, template-path safety, real integration coverage, and CI guardrails).
- Document in `AGENTS.md` that agents must never push to remotes.
- Document that JSON error messages may include external tool output for
  recovery.
- Add deterministic JSON error contract tests for share, release, and package
  invalid-state paths.
- Add a Finnish translation of the Quickly man page (`docs/man/fi/man1/quickly.1`).
- Add translated Quickly man pages for German, Spanish, French, Portuguese,
  Russian, and Chinese (`zh_CN`).
- Add a complete Finnish translation of the user-facing documentation under
  `docs/fi/` (English remains canonical).
- Add targeted tests for i18n and package error/edge paths to raise coverage.
- Add in-process tests for i18n, cli, and git error/edge paths to raise coverage further.
- Add targeted tests for package, release, and entrypoint edge paths to raise coverage.
- Add targeted tests for share and tutorial error/edge paths to raise coverage.
- Add targeted tests for templates, render, project, and design edge paths.
- Allow `quickly share ppa` to target multiple Ubuntu series in one run with
  per-series default versioning and per-series JSON output.
- Ignore local coverage artifacts (`.coverage`, `htmlcov/`) in Git.
- Remove unused test imports reported by ruff.
- Harden GitHub mirror clone against Codeberg 504 errors with more retries/backoff.
- Extend JSON error contract tests for existing release tags, invalid share
  distribution/version, and invalid package entry points.
- Lock JSON success payload fields for new/add, i18n compile, run/edit/design,
  package, and release command paths.
- Lock save/license/share JSON payload fields and add a legacy flat-layout JSON
  command test that confirms metadata is not migrated.
- Add JSON error contract tests for invalid share signing keys and invalid
  package version/maintainer/desktop/changelog configuration fields.
- Expand package/share invalid-config JSON error coverage (section/priority/
  architecture/distribution/depends/source-exclude, missing LICENSE file,
  malformed PPA config table, blank signing key).
- Document that metadata-reading commands do not migrate legacy `quickly.json`
  files.
- Lock run-success and missing-editor JSON contract paths.
- Add real `msgfmt` and Git smoke integration to the Debian CI job.
- Add `ruff` and `coverage` checks to CI and document `unittest` as the
  canonical test runner.
- Mark Phase 18 (1.0 readiness hardening) complete in the plan.
- Fix a `tomllib`/`tomli` fallback typing issue found by mypy.
- Add layout resolution regression test for src-layout and legacy flat-layout
  projects.
- Reject symlinked template directories that escape the template root and lock
  run_tool error formatting to tool name plus output (no command arguments).
- Update man page and command docs to note that new projects already include
  the About dialog and fix man page formatting.

### Fixed

- Update GitHub Actions smoke tests for the default `src/` project layout and
  the built-in About dialog in generated `ubuntu-application` projects.
- Return a structured JSON error (exit code 130) when a `--json` command is
  interrupted.
- Avoid duplicate stderr error output when a `--json` share upload fails.
- Reject `quickly share --json` without `--dry-run` or `--yes` before
  repository checks, matching the JSON release contract.
- Reject template symlinks and template files that escape the template root
  during project generation.

## 0.3.0 - 2026-12-25

### Fixed

- Retry Codeberg clone in the GitHub mirror workflow to handle transient 504
  errors.

### Added

- Add a default About dialog and gettext localization scaffold to generated
  `ubuntu-application` projects (`i18n.py`, translatable UI strings, and `po/`).
- Install compiled locale catalogs from `po/locale` in generated Debian and PPA
  source packages when present.
- Add `quickly i18n compile` to build gettext `.mo` catalogs for generated
  projects.
- Add tests for generated i18n locale selection fallbacks.
- Document the gettext domain and translation workflow for generated projects.
- Document that generated projects set GtkBuilder's translation domain in code
  instead of relying on Cambalache-exported `<interface domain="...">`.

### Changed

- Generate new `ubuntu-application` projects with a `src/<package>/` layout by
  default.
- Resolve project package paths from `src/` first and fall back to legacy
  flat-layout projects.
- Run src-layout projects with `PYTHONPATH` pointing at `src/` so `quickly run`
  works without installation.
- Make generated i18n locale lookup prefer the active language catalog and
  document `LANGUAGE=... quickly run` for translation testing.

## 0.2.0 - 2026-12-25 (interim tag)

### Fixed

- Mark the GitHub Actions workspace as a safe Git directory in the Debian
  container CI job.

### Added

- Add `scripts/publish-ppa.sh` to build signed source packages for multiple
  Ubuntu series and optionally upload them to a Launchpad PPA.
- Reuse one original source tarball across series in `scripts/publish-ppa.sh`
  and add `--no-orig`/`--include-orig`/`--orig-file` to avoid Launchpad
  orig-content mismatches.
- Document maintainer Debian and Launchpad PPA release scripts in
  `docs/en/quickly-release.md`.
- Add a GitHub mirror workflow for the Codeberg repository.
- Add Phase 14 plan for src-layout generated projects.

### Changed

- Mark Phase 13.1 complete after clean Debian installation verification and
  publication of the `quickly_0.1.2-1_all.deb` asset on Codeberg.
- Mark Phase 13.2 complete after Launchpad PPA source uploads were published.
- Mark Phase 9 complete after verifying the first GitHub Actions CI run on the
  Codeberg mirror.
- Add Ubuntu PPA installation instructions to the README.

## 0.1.2 - 2026-12-24

### Changed

- Align installation and CI documentation with the Debian release workflow.
- Add Debian package installation instructions to the README.

## 0.1.1 - 2026-12-24

### Fixed

- Prevent Debian's post-installation script from byte-compiling template data.
- Handle terminal interrupts in `quickly run` and generated GTK applications.

## 0.1.0 - 2026-12-24

### Added

- Add Debian source and binary packaging for Quickly, a reproducible release
  build script and initial Codeberg release notes.
- Include the versioned upstream changelog in Debian packages.

- Add the `quickly(1)` manual page and include it in Python package installs.

- Document Codeberg feedback and add a bug-report template. Record the
  localization scope and English fallback approach.

- Document the user template directory spelling and installation commands.

- Discover user templates and snippets automatically under the XDG
  configuration directory, defaulting to `~/.config/quickly/`.

- Support external template collections through `QUICKLY_TEMPLATE_PATH`,
  including a documented example and snippet discovery.
- Record generator, schema, and template versions in new projects and document
  compatibility with older project metadata.
- Added GitHub Actions CI for Python tests, Debian integration tests, and
  installed wheel verification.
- Added a follow-up roadmap for distribution, CI, compatibility, templates,
  feedback, and localization.
- Added `quickly save "message"` for local Git commits, including JSON results
  and actionable staging and commit errors.
- Added `quickly share ppa` and `quickly share --ppa` for confirmed
  Launchpad source-package uploads, with local previews and JSON results.
- Expanded Git initialization and first-commit documentation, including
  `--no-git` and recovery instructions.
- Verify Git initialization for `quickly new` and document the existing
  `--no-git` opt-out in the development plan.
- Added a plan for Git-based `quickly save "commit message"` as Phase 7.
- Added the Phase 6 plan for Launchpad PPA publishing through an extensible
  `quickly share` command.
- Added opt-in `--json` results with structured paths, next steps, errors,
  command data, and documented exit codes.
- Added a local `quickly release` workflow with a preview, confirmation,
  committed-source artifacts, and an annotated Git tag.
- Added `quickly edit` to open project Python and GTK UI sources using
  the configured `EDITOR` command.
- Added the optional `quickly add about` GTK dialog snippet and documented
  feature snippet conventions.
- Added configurable Debian package metadata, packaged changelogs and license documents, and the `quickly package --source` archive option.
- Added a plan for optional machine-readable `--json` command output.
- Clarified CLI compatibility requirements for the planned `--json` flag.
- Documented AI tool integration as a goal for planned JSON output.
- Added structured result fields, error status, and exit codes to the JSON output plan.
- Added the guided `quickly tutorial` command with temporary and chosen project locations, license selection, and project copying.
- Added source and template SPDX notices, a documented license boundary, and an explicit `--license none` choice.
- Updated Debian copyright metadata and the development plan to describe the template permission.
- Added a template output permission and Debian copyright metadata distinguishing Quickly from generated projects.
- Added selected SPDX notices to newly generated source and UI files.
- Added a prioritized development plan in `docs/en/plans/readme.md` and linked it from repository workflow instructions.
- Refined the plan with temporary or user-selected tutorial projects, configurable package metadata, historical template references for `add`, and `EDITOR`-based editing.
- Added English user documentation under `docs/en/` and made the root README a short overview and index.
- Added `quickly --about` to display the application version and developer.
- Added a `quickly new --license` option for selecting any supported project license.
- Added configurable license metadata and descriptions to the Ubuntu application template.
- Added `quickly license <SPDX identifier>` to set the current generated project's license text and metadata.
- Added project-specific instructions in `AGENTS.md`.

### Changed

- Moved Quickly's own Codeberg Debian release and subsequent Launchpad PPA
  distribution to the final roadmap phase.
- Use the familiar Bash `source` command for virtual environment activation
  in installation and CI guides.
- Clarified that Quickly's planned distribution is a Codeberg `.deb` first
  and a Launchpad PPA later.
- Document normal source installation separately from editable development
  installation and distinguish the unrelated PyPI package named quickly.
- Prioritized Codeberg `.deb` releases for Quickly itself and deferred PPA
  distribution to a later step.
- Updated the CI roadmap to prefer GitHub Actions on a planned Codeberg mirror.
- Include commit and stash examples in dirty-working-tree errors for releases
  and PPA publishing.
- Show changed paths when a release or PPA upload requires a clean working
  tree, and clarify Quilt and missing-dput guidance.
- Clarify release and PPA prerequisites in the plan and provide explicit
  tutorial JSON and missing-dput error messages.
- Improve Cambalache setup guidance, UI file discovery, and launch error reporting.
- Search project subdirectories for Cambalache `.cmb` files when running `quickly design`.
- Generated projects now have no license selected by default; `--license` or `quickly license` selects project terms explicitly.
- Configure the package version from `quickly/_versio.py` so it has one source of truth.
- Reference the GPL license file using metadata syntax supported by the declared setuptools minimum.
- Added Quickly's own GPL-3.0-or-later license and package metadata.
- Added Quickly version and developer metadata in `quickly/_versio.py`.
