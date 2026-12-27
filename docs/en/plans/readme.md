# Quickly development plan

This plan prioritizes improvements to Quickly, a GTK 4 and Python project
generator. Start with the phase marked **Next** and update its status when the
work is completed or reprioritized. Phase 22 is complete, and no phase is marked **Next**.
Phase 17 is the only planned phase left.
Smaller items postponed in completed phases are listed under
[Deferred items](#deferred-items).

## Phase 1: guided tutorial

**Status: Complete**

`quickly tutorial` creates a project from any directory. It supports a temporary
location or a parent directory chosen with `--dir`. The user can select the
name and license interactively or with `--name` and `--license`.

The tutorial guides the user through the source, UI, and application run. It
supports going back and quitting. Projects are kept on exit, and the user can
copy one to an existing directory without overwriting files. The tutorial
explains license selection and the boundary between Quickly and generated code.
The [tutorial guide](../tutorial.md) documents the workflow.

## Phase 2: configurable Debian packaging

**Status: Complete**

Make generated application package metadata configurable in the generated
project. Avoid fixed package values in Quickly's implementation, especially
runtime dependencies, because fixed values make the generator age as templates
and applications change.

Use the generated project's configuration, such as `pyproject.toml`, as the
source of truth for package name, version, description, license, runtime
requirements, and other package fields. Validate missing or invalid values with
clear messages.

Scope to consider:

- Read package metadata and dependencies from project configuration.
- Add a clear version and changelog workflow.
- Support a source archive alongside the `.deb` package.
- Confirm package contents and runtime metadata against the generated app.

Completion criteria:

- A generated project can configure its package metadata without editing
  Quickly's implementation.
- Changing the project's dependencies changes the generated package's
  dependency metadata.
- Package output includes an identifiable version and license.
- Local package creation works without a hosting-service account.

`quickly package` now reads project metadata and the
`[tool.quickly.debian]` settings from `pyproject.toml`. It includes the selected
license, copyright information, and a changelog in the binary package.
`--source` also creates a project source archive. The
[packaging guide](../packaging.md) documents configuration and migration.

## Phase 3: template-based `quickly add` features

**Status: Complete**

Expand `quickly add` with useful optional application pieces, starting with an
About dialog or page. Consider preferences and localization scaffolding after
the first feature has a clear integration pattern. Do not add these features
to every generated application by default.

Before implementation, inspect the historical Quickly 12.08.1 source and
Ubuntu application template as structural references:

- [Quickly 12.08.1 source archive](https://archive.ubuntu.com/ubuntu/pool/universe/q/quickly/quickly_12.08.1.orig.tar.gz)
- [Quickly Ubuntu template package](https://archive.ubuntu.com/ubuntu/pool/universe/q/quickly/quickly-ubuntu-template_12.08.1-0ubuntu2_all.deb)
- [Historical `quickly add dialog` example](https://askubuntu.com/questions/155581/how-can-i-add-new-window-to-my-project-in-using-quickly/195455)

Review how the old template associates a command with generated source and UI
files. Reuse useful template structure while keeping the current GTK 4,
Python, and template-rendering conventions.

Completion criteria:

- `quickly add about` creates all required source and UI files for the current
  template.
- The command gives a concise integration example and lists created files.
- Repeated additions do not overwrite existing user files.
- The feature and its generated files are documented in English.

The historical 12.08.1 archive uses an add dispatcher that discovers plugins
in `store/` and pairs Python modules with UI definitions. The current
implementation uses per-template snippet directories and GTK 4 Builder files.
`quickly add about` generates an optional dialog and prints integration
instructions. Existing `quickly add window NAME` syntax remains supported.
Preferences and localization scaffolding can be considered as later features.

## Phase 4: editor convenience

**Status: Complete**

Add `quickly edit` as a small convenience command that opens the current
project's source files in the user's editor. Respect the `EDITOR`
environment variable. Parse it safely, report a clear error if it is missing
or unusable, and avoid silently falling back to a hard-coded editor.

Completion criteria:

- The command works from a project directory or its subdirectories.
- It opens the project source files with the configured editor.
- Missing or invalid editor configuration produces actionable help.

`quickly edit` opens Python and GTK UI sources from the project root using
`EDITOR`. It parses arguments without a shell, skips generated directories,
and reports editor launch failures and exit codes.

## Phase 5: release workflow

**Status: Complete**

After package metadata and version handling are reliable, consider a local
`quickly release` command that prepares a release package and source archive
and creates a Git tag after the user reviews the release details.

Keep the first release workflow independent of a hosting service. Add
publishing integration only after selecting and documenting a current release
target and its authentication flow.

`quickly release` previews a clean Git commit, builds the Debian package and
source archive from its snapshot, and creates an annotated tag after
confirmation. It supports `--dry-run`, `--yes`, and a custom tag name.
An unclean working tree stops the command before the preview or build and
the error lists the paths reported by `git status --porcelain`. It suggests
committing or using `git stash -u` to include untracked files. Sharing uses
the same check and guidance.
See the [release guide](../releases.md) for limitations and recovery.

## Planned across commands: `--json` output

**Status: Complete**

Add an optional `--json` flag to Quickly commands so scripts and other tools
can read their results from stdout. Without the flag, keep the current human
readable terminal output.

The longer term goal is to let AI tools invoke Quickly and consume command
results reliably. Use documented, predictable fields so an integration can
identify created files, project settings, and errors without parsing terminal
messages. Keep the CLI usable by people in a terminal.

Adding `--json` must preserve the command's existing arguments and behavior.
For example, `quickly add window about` keeps its current syntax and
`quickly add window about --json` requests the same operation with JSON output.
If the shorthand `quickly add about-window` is introduced, it must likewise
accept `quickly add about-window --json` with identical behavior.

Define the output format before implementing commands. Each command should
return valid JSON with documented fields for its results. Keep diagnostic
messages on stderr when JSON output is selected. Document how errors and exit
codes are represented so callers can handle failures consistently.

Use a structured result with `status`, `created`, `modified`, and `next_steps`
where applicable. Return `status: "error"` and a `message` in the JSON result
on failure. Exit with code 0 on success and a nonzero code on failure. Keep
existing field names and types stable when adding fields such as `warnings`
and `requires_restart`.

`tutorial` does not support `--json` in interactive mode. It returns an
error with the message `tutorial does not support --json in interactive mode`
before creating a project or prompting. Use `new` for noninteractive creation.
Avoid mixing prompts with JSON on stdout.

Completion criteria

- Commands support an opt-in JSON result where applicable.
- The default output remains readable in a terminal.
- Existing command forms continue to work with and without `--json`.
- Documentation describes result fields, errors, and exit codes.
- Tests parse stdout as JSON and check that diagnostics do not appear in it.
- Successful and failed commands return matching JSON status and exit codes.
- Additional fields can be introduced without changing existing result fields.

The [JSON guide](../json.md) documents the implemented result format.
Commands support opt-in JSON output, with explicit restrictions for interactive
tutorials and release confirmation. The initial planned phases are complete.

## Phase 6: PPA publishing

**Status: Complete**

Add a local-to-Launchpad publishing workflow through `quickly share`. Support
Ubuntu Personal Package Archives first and leave room for additional publishing
targets. Keep `quickly package` and `quickly release` local and unchanged.

### 6.1: target selection and configuration

Support `quickly share ppa` and `quickly share --ppa` as equivalent forms
using the configured default. Allow an explicit destination with
`quickly share ppa --ppa OWNER/NAME`. Reject conflicting targets and report
missing configuration before performing any upload.

Read project defaults from `[tool.quickly.share.ppa]` in `pyproject.toml`.
Define `name` as the Launchpad owner and PPA name, `distribution` as the
Ubuntu series codename, and an optional `version` override for the Debian
package version. Document precedence and how to select a new version for each
upload. Keep credentials and signing secrets outside the project configuration.

Separate target selection from the PPA implementation so future targets can
define their own configuration, preparation, and upload steps.

### 6.2: Debian source package

Generate the Debian packaging files needed for a source-only upload, including
`debian/control`, `debian/changelog`, `debian/rules`, `debian/copyright`,
and `debian/source/format`. Reuse the project metadata and dependency
configuration from Phase 2. Derive build dependencies and installation rules
from the application layout and document any additional configuration.

Use Debian source format `3.0 (quilt)`, recorded in `debian/source/format`.
Separate `debian/patches/` entries are not expected because Quickly generates
packaging directly from project metadata.
Produce the matching upstream tarball and Debian packaging archive. Use the target
Ubuntu codename in the changelog and a valid, configurable package version.
Build the source `.dsc` and `_source.changes` with Debian packaging tools.
Prepare from a clean Git commit, honoring the project's source exclusions and
avoiding uncommitted files. Keep generated packaging in a temporary build area.

### 6.3: review and upload

Provide `--dry-run` to validate local settings and preview the target, version,
series, commit, and artifact paths without uploading. Require confirmation
before sending anything to Launchpad. Support `--yes` for explicitly
authorized automation and require it with `--json` when uploading.

Use the user's configured package-signing identity and `dput` to upload the
signed source changes and referenced files. Check required tools and report
signing or upload failures with actionable messages. Never silently choose
another PPA or upload to the primary Ubuntu archive. Report the PPA URL and
distinguish a successful upload from a completed Launchpad build or publication.
Leave generated artifacts available for inspection when upload fails.
If `dput` is missing, report
`dput was not found. Install it with: sudo apt install dput`.

### 6.4: documentation and verification

Document prerequisites, supported command forms, configuration, local preview,
versioning, confirmation, and recovery from rejected uploads. Describe the
Launchpad account, PPA access, and signing prerequisites with links to the
[Launchpad upload guide](https://ubuntu.com/docs/launchpad/user/how-to/packaging/ppa-package-upload/)
and [source package guide](https://ubuntu.com/docs/launchpad/user/reference/packaging/ppas/building-a-source-package/).

Keep the existing human-readable output and `--json` result schema. Include
the target, series, version, artifact paths, upload state, and PPA URL in
command data where applicable. Failures must return a nonzero exit code.

Completion criteria

- Both default command forms resolve to the same configured PPA.
- A source-only package can be built locally from committed project files.
- Dry runs and cancelled requests never upload or modify the repository.
- Tests cover configuration, source package contents, confirmation, JSON,
  missing tools, and failed uploads using a simulated uploader.
- No automated test uploads a package to Launchpad.

The [PPA guide](../ppa.md) documents `quickly share`, configuration, and
recovery. Source and binary builds are verified locally. Upload tests use
simulated signing and upload tools.

## Phase 7: Git save convenience

**Status: Complete**

Bring the familiar `quickly save "commit message"` workflow to Git. Implement
it as a small wrapper around `git add -A` followed by
`git commit -m "commit message"` from the project root.

`quickly new` already supports `--no-git` to skip initialization. By default
it now checks that `git init` succeeds and that the generated project is the
repository root. Missing Git produces a message suggesting `--no-git`.
The tutorial continues to create projects without Git.

Require a nonempty message and an existing Git repository. Respect the user's
Git identity and ignore rules. Stage additions, modifications, and deletions
through Git's normal behavior. Explain that previously staged changes are also
included in the commit. Do not initialize a repository or push to a remote.

Stop if staging fails. If there are no changes, report that there is nothing
to commit. If committing fails, report Git's error and explain that staged
changes may remain. Return the new commit ID on success and preserve the
existing `--json` result format and exit-code conventions.

Use shared repository checks for `save`, `release`, and the Phase 6
`share` workflow. Require a commit and clean working tree where release or
publishing needs them. Never initialize Git implicitly from these commands.

Completion criteria

- The example command creates a commit containing the project's changes.
- The command works from project subdirectories and preserves the message.
- Missing Git identity, staging failures, and commit failures are reported.
- When Git identity is missing, show the commands
  `git config --global user.name "Your Name"` and
  `git config --global user.email "you@example.com"` as examples to replace
  with the user's own details. Mention that omitting `--global` sets the
  identity for the current repository. Explain that staged changes may remain
  after failure.
- Tests use temporary repositories and cover additions, deletions, clean trees,
  failure handling, and JSON output.
- The command reference explains staging behavior and the changelog records
  the feature when implemented.

`quickly save` stages and commits changes from the project root using shared
Git repository checks. It reports the commit ID, handles clean trees, and
provides Git identity guidance when committing fails without an identity.
See the [Git guide](../git.md) for staging behavior and recovery.

## Follow-up roadmap

The initial workflow phases are complete, including `quickly save` in Phase 7.
The following phases are proposals for the next development cycle. Confirm
distribution choices before publishing anything externally.

## Phase 8: distribution decisions

**Status: Complete**

The final distribution phase is Phase 13. Quickly's own `.deb` will be
released through Codeberg first, followed by a Launchpad PPA. Keep standard
and editable source installations available during development.

Debian packaging is implemented under Phase 13.1. PyPI and Flatpak remain
optional future choices.

## Phase 9: continuous integration

**Status: Complete**

Run CI on GitHub Actions through a GitHub mirror of the Codeberg
repository. Codeberg remains the primary repository. The GitHub mirror is
configured and the mirror workflow keeps GitHub in sync with Codeberg.
Evaluate Woodpecker as a fallback if needed, using the
[Codeberg CI guide](https://docs.codeberg.org/ci/).

Run checks on mirrored commits and on pull requests opened on GitHub. The
mirror updates trigger the intended workflows. Results are visible in GitHub
Actions for the mirrored repository.

Cover supported Python versions, a Debian environment for package builds, and
installation from the built wheel. Use simulated upload and signing tools for
PPA tests. Report skipped integration tests explicitly. Keep publishing outside
ordinary CI jobs.

The GitHub Actions workflow is in `.github/workflows/ci.yml`. It runs a Python
version matrix and a Debian build-and-install job. The first hosted run was
verified after the mirror was created. See the [CI guide](../ci.md).

Completion criteria

- CI reports test and package-build failures on commits and pull requests.
- The pipeline never uploads to Launchpad during tests.
- Contributors can reproduce the checks locally.

## Phase 10: versions and project compatibility

**Status: Complete**

Define separate versions for Quickly, the project metadata schema, and
template revisions. Record enough information in newly generated projects to
identify their origin. Document how older projects without version fields are
handled and test representative older projects.

Evaluate a future `quickly upgrade` command after defining migration rules.
Any migration must preview changes and preserve user edits and license choices.
Document compatibility limits and recovery before claiming a guarantee.

New projects record the generator, schema, and template versions independently.
Legacy metadata remains readable without being rewritten. Newer known schema
and template revisions are rejected by metadata readers with update guidance.
Tests cover legacy metadata and unsupported revisions. The
[compatibility guide](../compatibility.md) documents the limits. The
`quickly upgrade` command was added later in Phase 22.3.

## Phase 11: template extensibility

**Status: Complete**

Document the bundled `ubuntu-application` template and its snippet layout.
Decide whether user-supplied templates are a supported interface. The current
CLI discovers bundled directories; it has no configured external template
search path.

If external templates are adopted, define discovery, naming, variables,
license notices, validation, and collision handling. Add an example template
and tests for generating projects and adding snippets from it.

External collections are supported through `QUICKLY_TEMPLATE_PATH`.
Names are unique across collections and bundled templates. Template metadata
is validated before creation, and snippets use the same rendering and
license handling as bundled material. The [custom template guide](../custom-templates.md)
and `examples/custom-templates` describe the format. Tests cover generation,
snippets, collisions and version checks.

## Phase 12: feedback and localization

**Status: Complete**

Document the repository's issue tracker and add a bug-report template covering
version, reproduction steps, expected behavior, and relevant output. Provide
an explicit feedback route without automatically sending diagnostics.

Evaluate localization of CLI messages and generated application strings as
separate work. Define translation extraction and fallback behavior before
committing to supported languages. English remains the default.

The [feedback guide](../feedback.md) links to Codeberg Issues and describes
manual reporting. A repository issue template collects reproduction details.
The guide outlines separate CLI and generated application localization needs.
CLI translations remain deferred until language support and catalogs are
maintained.

## Phase 13: distribute Quickly itself

**Status: Complete (final distribution phase)**

### 13.1: Codeberg Debian release

**Status: Complete**

Complete Debian packaging metadata, declare runtime dependencies, and install
the CLI, bundled templates, snippets, and license notices. Keep the version
sourced from `quickly/_versio.py`.
Install the provided `docs/man/quickly.1` manual in the system man1 directory.

Build and install the `.deb` in a clean Debian or Ubuntu environment. Run the
CLI outside the checkout, including project generation and optional snippets.
Document a repeatable Codeberg release process and installation from the
release asset.

Debian packaging and the committed-source build script are implemented.
The [release guide](../quickly-release.md) and [release notes](../release-notes.md)
describe the initial package. A clean Debian/Ubuntu installation was verified
and the `quickly_0.1.2-1_all.deb` release asset was published on Codeberg.

### 13.2: Launchpad PPA

**Status: Complete**

After the Codeberg `.deb` release workflow is established, prepare Quickly's
own Debian source package for Launchpad. Select supported Ubuntu series and
document versioning, signing, upload confirmation, and installation.

Verify the source package locally before any authorized upload. Document the
PPA release procedure and distinguish uploaded packages from published builds.
Keep publishing outside ordinary CI jobs.

The maintainer PPA script (`scripts/publish-ppa.sh`) builds signed source
packages per Ubuntu series and supports optional `dput` upload. The
[release guide](../quickly-release.md) documents the workflow. Quickly
`0.1.2-1ppa1` source packages were uploaded to
`ppa:lahtis/quickly` and published for the selected Ubuntu series.

## Phase 14: src-layout for generated projects

**Status: Complete**

Change the default generated project structure to a `src/` layout while keeping
existing flat-layout projects working.

Target structure for new projects:

```text
my-app/
├── CHANGELOG.md
├── .gitignore
├── pyproject.toml
├── quickly.json
├── README.md
├── my-app.desktop
└── src/
    └── my_app/
        ├── __init__.py
        ├── __main__.py
        ├── app.py
        ├── window.py
        └── ui/
            └── main.ui
```

### 14.1: package source resolution

Add a shared helper in `quickly/project.py` (for example `package_dir` or
`source_root`) that resolves the Python package directory. Resolution order:

1. `root/src/<pkg>` (new default)
2. `root/<pkg>` (legacy flat layout)

Update commands to use the helper instead of `root / project["pkg"]`:
`run`, `edit`, `design`, `add`, `license`, `package`, and `release`.

### 14.2: template and metadata

Move `quickly/templates/ubuntu-application/{{pkg}}/` to
`quickly/templates/ubuntu-application/src/{{pkg}}/`. Update the template
`pyproject.toml` for src-layout package discovery and package data. Update
generated README text to match the new structure.

Record layout metadata in `quickly.json` for new projects if needed (optional
field, schema-compatible). Bump the template version because the generated
structure changes.

### 14.3: run behavior

Keep `quickly run` working without installing the project. When the package is
under `src/`, run with `PYTHONPATH` pointing at the source root (project root
remains the working directory). Legacy flat-layout projects keep the current
behavior.

### 14.4: compatibility, tests, and docs

- New projects use src-layout by default.
- Existing flat-layout projects continue to work without migration.
- Add tests for src-layout generation, command behavior, and legacy fallback.
- Update `docs/en/templates.md`, `docs/en/commands.md` as needed, and
  `docs/en/compatibility.md`.
- Add a changelog entry.

Completion criteria

- `quickly new` creates `src/<pkg>/...` by default.
- `quickly run/edit/design/add/license/package/release` work with src-layout
  projects.
- Existing flat-layout projects continue to work.
- Documentation and tests cover the new default and legacy fallback.

## Phase 15: optional windows and localization in generated apps

**Status: Complete**

Add optional windows and localization scaffolding to the generated
`ubuntu-application` template. The goal is a ready-to-extend app with common
windows and a working translation layout, without forcing app-specific content.

### 15.1: scope and UX decisions

- Decide which windows are generated for `quickly new` by default (candidate:
  main window + About dialog; Preferences window only if it has a minimal,
  useful placeholder).
- Keep `quickly add window <name>` for custom windows. Decide whether `quickly
  add about` / `quickly add preferences` remain as commands for older or
  minimal projects.
- Define the default locale/domain name (project/package name) and where
  translation files live in the source tree.

### 15.2: localization scaffold

- Add gettext-compatible scaffolding to generated projects:
  - `po/POTFILES` (or equivalent source list), `po/LINGUAS`, `po/<domain>.pot`
    placeholder/workflow as appropriate.
  - Python/UI string marking convention (`_()` / translatable GtkBuilder
    strings) documented for the template.
- Initialize localization at startup (bind text domain / locale directory) with
  a layout that works both from source (`quickly run`) and when installed.
- Keep the implementation dependency-light (standard library `gettext` +
  GTK/GObject conventions).

### 15.3: template and command changes

- Update `quickly/templates/ubuntu-application/` to include the selected
  default windows and localization files.
- Update snippets/`quickly add` so generated windows use the same i18n
  conventions.
- Bump template version / schema metadata as needed and keep legacy project
  fallback behavior unchanged.

### 15.4: packaging and runtime

- Ensure `quickly package` and `quickly share` install locale/catalog files to
  the correct system location.
- Ensure desktop/UI assets referenced by optional windows are included in
  package data.
- Verify source runs (`quickly run`) find local translations without install.

### 15.5: tests and documentation

- Add tests for generated file tree, i18n initialization hooks, and packaging of
  locale assets.
- Update docs (`docs/en/templates.md`, commands docs, tutorial/man page if
  affected) with the new default layout and localization workflow.
- Add changelog entry when implemented.

Completion criteria

- New projects include the selected optional windows and localization scaffold
  by default.
- Generated code and UI strings follow the documented localization convention.
- `quickly run`, `quickly package`, and `quickly share` handle the new assets.
- Existing projects continue to work without migration.
- Tests and documentation cover the new defaults.

## Phase 16: i18n helper commands

**Status: Complete (compile; update remains documented-only)**

Add optional helper commands for the generated project's gettext workflow.
Keep the workflow usable without these commands; the commands should wrap the
standard tools documented in `docs/en/localization.md`.

### 16.1: `quickly i18n compile`

- Add a command that compiles `po/<lang>.po` files into
  `po/locale/<lang>/LC_MESSAGES/<domain>.mo`.
- Domain comes from the project package name (`project["pkg"]`) unless the
  project metadata later defines an explicit domain.
- Compile all languages listed in `po/LINGUAS` by default, or a specific
  language when requested.
- Require `msgfmt`; report a clear error when it is missing.
- Support `--dry-run`/`--json` style output consistent with other commands.

### 16.2: `quickly i18n update` (decision before implementation)

- Evaluate whether to wrap POT/PO updates:
  - extract Python strings with `xgettext -L Python --keyword=_`
  - extract GtkBuilder strings with `xgettext -L Glade -j`
  - update/create `.po` files with `msgmerge`/`msginit`
- Keep `po/POTFILES.in` as the source list if implemented.
- If the extraction rules become fragile, keep `update` documented-only and
  implement only `compile`.

### 16.3: tests and docs

- Add tests for compile success, missing `msgfmt`, missing PO/LINGUAS, and JSON
  output.
- Update `docs/en/localization.md` and command docs/man page.
- Add changelog entry.

Completion criteria

- `quickly i18n compile` produces catalogs in the runtime/packaging path.
- Errors are actionable when gettext tools or translation files are missing.
- Existing projects without `po/` remain unaffected.
- Docs and tests cover the command.

## Phase 17: optional SHL localization engine

**Status: Planned**

Evaluate and, if approved, integrate SHL (Self-Healing Localization) as an
optional localization engine for generated projects. SHL is a separate project
by the same author as Quickly.

### Disclosure and defaults (required)

- Gettext remains the default localization model for generated projects.
- SHL is opt-in later, never the default. The planned interface is an explicit
  `--engine=shl` selection (for example `quickly add localization --engine=shl`
  or an explicit template option). It must never be selected silently.
- Documentation must state clearly that SHL is a separate project by the same
  author as Quickly, and link to the SHL repository.
- The CLI/docs must explain what SHL is for (automatic machine-translation of
  missing keys, no manual `.po` workflow), who it fits, and its limits.
- State SHL's beta status and risks/limits (provider quality, API keys/cost,
  network use, no user-content translation, API changes before 1.0).
- Any command that adds SHL must show that it adds an external dependency and
  where that dependency comes from.
- Changelog/release notes must describe it as "Optional SHL localization engine
  (separate project by the same author)".

### Technical plan (if implemented)

- Keep gettext scaffold intact; do not replace it.
- Define integration shape: snippet/add command and/or template option.
- Map SHL JSON locale model to Quickly project layout and runtime.
- Avoid coupling Quickly core to SHL runtime; prefer generated-project
  dependency/config only.
- Add tests/docs for opt-in behavior, disclosure text, and generated project
  behavior.

### SHL is a library (integration constraints)

- **No `quickly i18n` commands for SHL.** `quickly i18n compile` is
  gettext-specific (`.po` -> `.mo` build step). SHL stores translations in
  `locales/<lang>.json` at runtime; there is no equivalent compile step. For
  `engine=shl`, i18n commands are not applicable (or should report that
  clearly).
- **Integration is code-level, not a new CLI workflow.** `quickly add
  localization --engine=shl` should add:
  - `self-healing-localization` to generated project `pyproject.toml`
    dependencies
  - a small `i18n.py` wrapper that calls `LocalizationEngine`
  - a `locales/` directory
  - `localization.engine: "shl"` in `quickly.json`
  It must not add new build commands or `.po` files.
- **Packaging is simpler but different.** `quickly package` and `quickly share`
  must include `locales/*.json` as application data (no `msgfmt`, no
  `/usr/share/locale` catalog path).
- **Runtime dependency.** SHL is a normal Python dependency of the generated
  project (installed/vendored by the project), not a Quickly runtime
  dependency.
- **Scanning belongs to SHL.** SHL's own scanner recognizes `_()`, `gettext()`,
  `ngettext()` etc. Quickly only wires the library in; it does not implement
  scanning.
- **Validate before publishing snippet:** test end-to-end with a real generated
  GTK app (source run + packaged run), especially string extraction/translation
  behavior for Python and UI files. Shared SHL/Quickly authorship is an
  advantage here: if needed, SHL's scanner can be extended to support
  Cambalache/GtkBuilder `.ui` files directly, but that belongs in SHL (not
  Quickly core) and must remain explicit in docs.

### Friction list (kitkalista)

- **GtkBuilder strings:** current UI uses `.ui` `translatable="yes"` strings
  loaded by GtkBuilder; SHL does not translate GtkBuilder XML automatically.
  Decide scope: code-only SHL strings, UI extraction, or a bridge.
- **Two string sources:** Python `_()`/`ui_text()` can align with SHL, but UI
  strings and Python strings must not diverge silently.
- **Dependency/config visibility:** generated project must show the added SHL
  dependency and config (`pyproject.toml`, README, command output). Default
  must not enable network translation or require API keys.
- **Packaging/data:** SHL JSON locale files/config must be included in package
  data and source archives; current packaging assumes package/UI files and
  compiled `.mo` catalogs.
- **Runtime path:** local locale/config paths must work in `quickly run`
  (source) and installed mode.
- **API stability:** SHL is beta; pin/wrap behind a small generated wrapper so
  upstream API changes do not leak through templates.
- **Disclosure/licensing:** SHL is MIT and same-author; integration must still
  be explicit and opt-in.
- **Bridge option:** SHL JSON catalogs can be exported to gettext `.po`/`.mo`
  files (and/or imported) to interoperate with the gettext workflow. Define this
  mapping before implementation (key/id format, plural/forms, context, domain).

Completion criteria

- SHL is opt-in and clearly disclosed as a same-author separate project.
- Gettext remains default and unchanged.
- Docs/changelog/release notes include the disclosure.
- Tests cover opt-in selection and generated output.

## Phase 18: 1.0 readiness hardening

**Status: Complete**

Harden contracts, safety boundaries, and developer guardrails before claiming
1.0 readiness. This phase is about stable behavior and documented guarantees,
not a version-number bump.

### 18.1: lock public contracts

- Lock `--json` output shape and semantics with tests and docs: field names and
  types, `status`/error behavior, exit codes, and stderr/stdout separation.
- Lock template metadata/schema expectations that generated projects and tools
  rely on (including layout and version fields).
- Lock the gettext/Cambalache localization contract for generated projects:
  domain selection, locale lookup (`po/locale` source runs, system locale
  installs), translatable string conventions, and `quickly i18n compile`
  behavior.
- Update command/reference docs when a contract is clarified.

Completion criteria:

- JSON contract tests cover success and failure paths for representative
  commands.
- Template/schema and localization rules are documented and regression-tested.
- Contract changes require an explicit changelog/doc update.

### 18.2: subprocess safety and error handling

- Audit subprocess boundaries (`git`, `dpkg-buildpackage`/`dpkg-deb`, `dput`,
  `msgfmt`, editor/desktop launchers): argv lists only, no shell execution,
  clear exit-code handling, and actionable errors.
- Ensure sensitive values (signing/upload details, environment secrets) are not
  leaked in normal output or error messages.
- Document failure modes users can recover from (missing tool, bad identity,
  failed upload/build, missing gettext tools).

Completion criteria:

- No `shell=True` subprocess execution in Quickly code.
- Tests cover missing-tool and nonzero-exit paths for key integrations.
- Error messages are actionable and do not expose secrets.

### 18.3: template path and layout safety

- Validate `QUICKLY_TEMPLATE_PATH` handling and template resolution boundaries;
  reject unsafe or ambiguous template paths/names.
- Add regression tests for path traversal/symlink edge cases where applicable.
- Keep src-layout default and legacy flat-layout fallback working with explicit
  tests.

Completion criteria:

- Template discovery/loading rejects unsafe traversal cases.
- Src-layout and legacy-layout projects both pass command-path tests.
- Custom-template behavior remains documented and covered.

### 18.4: real integration coverage

- Add at least one real-tool integration path in CI (in addition to simulated
  tests), preferably in the Debian job for `git` and/or `msgfmt`.
- Keep simulated tests for determinism, but do not rely on them alone for
  packaging/localization tool paths.
- Report skipped integration tests explicitly.

Completion criteria:

- CI runs at least one non-simulated integration check for a critical external
  tool path.
- Simulated and real-path coverage are both documented in `docs/en/ci.md`.

### 18.5: lightweight guardrails

- Add `ruff` and coverage reporting to CI (fast defaults; no heavy policy).
- Decide and document the canonical test runner (`unittest` is currently used by
  CI/docs; `pyproject.toml` also contains pytest config) so contributors have
  one clear command.
- Add `mypy` only when type annotations are maintained enough to provide value.

Completion criteria:

- CI includes lint and coverage checks.
- Contributor docs name one canonical local test command.
- Static-analysis scope is documented (what is enforced now vs deferred).

## Phase 19: Man page translations

**Status: Complete**

Add translations of the Quickly man page while keeping the English man page as
the canonical source.

Completion criteria:

- Translated man pages exist under `docs/man/<locale>/man1/quickly.1`.
- Packaging installs translated man pages to `share/man/<locale>/man1/`.
- English documentation remains the canonical source under `docs/en/` and
  `docs/man/quickly.1`.

## Phase 20: Finnish documentation translation

**Status: Complete**

Translate the user-facing documentation into Finnish under `docs/fi/` while
keeping English docs under `docs/en/` as the canonical source.

Completion criteria:

- `docs/fi/` mirrors the current `docs/en/` pages.
- Links and command names remain accurate.
- English remains canonical; Finnish docs are kept in sync when updated.

## Phase 21: Multi-series PPA sharing

**Status: Complete**

Allow `quickly share ppa` to target multiple Ubuntu series in one run.

Completion criteria:

- `--distribution` accepts comma/space-separated series (and config `distribution` may be a string containing them).
- For multiple series, Quickly builds/uploads one source package per series with a series-specific Debian version (default `{upstream}-0ppa1~{series}1`) unless an explicit version is given; explicit single-version override is rejected for multiple series.
- Dry-run/JSON show all planned series.
- Docs/changelog/tests updated.

## Phase 22: More templates and snippets

**Status: Complete**

Expand Quickly beyond the current single template and two snippets.

### 22.1: Snippet catalog

**Status: Complete, extended in 22.4**

Decisions made during implementation:

- Manifests have `name`, `version`, `description`, `requires_item`, `usage`, and
  `post_notes`. Every snippet only copies files, so `vars`, `requires`, `operations`,
  and anchor insertion were left out until a snippet needs them.
- Snippet files keep their real names instead of `templates/*.tpl`.
- Wiring was shown as instructions only. Phase 22.4 added automatic wiring.
- A repeated addition is refused, and a failed one is undone completely.

Goal: make `quickly add` useful for real project growth by adding a small,
well-supported snippet set and making snippets discoverable.

**Quality rules (always):**

- No empty shells: every UI and code template/snippet must have a working basic
  structure, safe `None`/error handling, and sensible placeholder variables.
- Proof required: add a smoke test for every template and snippet (rendering,
  `Gtk.Builder`/XML parse or equivalent check, and idempotence/no-overwrite).

#### 22.1.1: Deterministic snippet core

- Add a separate stdlib-only core module (for example `quickly/commands/snippets.py`
  or `quickly/snippets_core.py`) used by both CLI and future UI flows.
- Keep logic out of argument parsing: CLI/GTK call the same plan/apply API.

#### 22.1.2: Manifest-driven operations

- Each snippet has `snippet.json` metadata and templates (for example
  `quickly/snippets/<template>/<name>/snippet.json` + `templates/*.tpl`).
- Manifest fields: `name`, `version`, `description`, `vars` (defaults/validation),
  `requires` (template/markers), `operations`, and `post_notes`.
- Supported operations start small: `copy_template` (render placeholders, no
  overwrite by default). Add `insert_anchor`/JSON/desktop patch ops only when a
  real snippet needs them.
- Variable rendering derives safe forms explicitly (`module_name`, `class_name`,
  `kebab_name`) instead of trusting one raw string.
- License boundary: snippet templates/output are free for the generated project to
  use under the project owner's chosen terms (same boundary as template output).
  Do not inject Quickly's copyright/license headers into generated files; license
  headers are only optional user-controlled variables. Document the snippet
  template permission clearly (README/snippets notice or existing template-output
  permission).

#### 22.1.3: Safety, plan, and idempotence

- `plan_snippet()` computes a deterministic `Plan` (writes/skips/conflicts)
  before any mutation; `apply_snippet()` executes the plan.
- Support `--dry-run` (and JSON output) showing planned changes.
- Path safety: resolve targets and reject paths escaping the project root.
- No blind whole-file regex edits. Anchor insertions are allowed only in files
  owned/generated from Quickly templates that carry explicit markers (for example
  `# quickly:imports` / `# quickly:actions`); otherwise the snippet emits clear
  wiring instructions.
- Idempotent: repeated apply does not duplicate anchors/content.
- Rollback on failure: back up touched files to a temp snapshot and restore on
  exception.

#### 22.1.4: Discovery and help

- Add `quickly snippet list` (or `quickly add --list`) to list available
  snippets for the current template with a one-line description.
- `quickly add` with no snippet name also shows available snippets/help.
- `quickly add <name> --help` shows files/wiring/post-notes from metadata.
- Unknown snippet errors show available snippet names.
- JSON output includes snippet catalog / planned operations for tooling.

Acceptance criteria:

- Users can discover snippets without reading source.
- Plain+JSON tests cover list/help/unknown snippet, dry-run plan, no-overwrite,
  path escape rejection, idempotence, and rollback on failure.

#### 22.1.5: Initial useful snippets

- `preferences`/`settings`: GTK dialog/window + Python module + wiring point;
  persistence via simple XDG JSON config by default (GSettings only when
  justified). No Ubuntu Touch/CouchDB-era deps.
- `test`: minimal `tests/` scaffold + one passing smoke test using the project's
  documented test command.
- `url`/`open-link`: small helper using GTK/Gio platform handler; mocked tests.
- `dialog`/`module`: small reusable generator patterns with explicit wiring;
  do not duplicate existing `window`/`about`.

Acceptance criteria:

- Each snippet has manifest metadata, templates, tests, and generated-project
  smoke coverage.
- Generated files pass normal project checks; snippets do not overwrite existing
  files unless explicitly requested.
- Generated output contains no Quickly copyright/license header injection.

Reference (original Quickly snippets, for evaluation):

- Main window / menus: `dialog` (new dialog + wiring), `indicator` (AppIndicator),
  `help-guide` / `yelp` (help pages/menu integration).
- GTK/UI: `treeview` (list/table scaffold), `preferences` (settings window +
  persistence, e.g. GSettings/dconf).
- System integration: `desktop-entry` (`.desktop` file settings), `autostart`
  (start at login).

Note: original Quickly snippets were small code generators that could add files
and update related project wiring, not just editor text fragments. Treat
CouchDB and Ubuntu Touch/Qt-specific snippets as legacy/low priority.

### 22.2: Template catalog

**Status: Complete**

- Add bundled templates beyond `ubuntu-application`: `ubuntu-cli` and
  `python-library`, with tests and docs.
- `ubuntu-touch` was left out. It needs its own build tools and packaging, and a real
  device for testing.
- Keep template packaging/install rules and template-license boundaries explicit.

#### 22.2.1: `ubuntu-cli` template

**Status: Complete**

A command-line program that needs only Python: no GTK, desktop entry, or `po/`.
The working example counts lines, words, and characters.

- `NAME count [FILE...]` reads files, or standard input when none is given. `--json`
  prints structured results. `--version` and `--help` are available.
- Errors go to stderr. Exit codes: 0 for success, 1 for file errors, 2 for wrong usage.
- Files: `src/<pkg>/{__init__,__main__,cli,core}.py`, `tests/test_cli.py`,
  `pyproject.toml`, `quickly.json`, `README.md`, `CHANGELOG.md`, and `.gitignore`.

Templates define their default texts, next steps, and whether they have a user
interface in `_quickly_defaults`, so commands do not check template names for these.

Steps, one commit each:

1. Let `package`, `release`, and `share` use `[project.scripts]`.
2. Add the template, with a default description owned by each template.
3. Add the `command` and `module` snippets for it.
4. Make `design` explain that the project has no user interface. Update the guides
   and CI.

`i18n` and `tutorial` stay GTK-only in the first version.

Completion criteria:

- The generated program works and its own tests pass.
- The program installed from its `.deb` package works without GTK.
- Existing `ubuntu-application` projects behave as before.

#### 22.2.2: `python-library` template

**Status: Complete**

A library that other Python programs import. It has no command of its own and needs
only Python. The working example, `make_slug("Hyvää päivää!")`, returns
`"hyvaa-paivaa"` and raises `ValueError` when no usable text remains.

- Files: `src/<pkg>/{__init__,slug}.py`, `src/<pkg>/py.typed`, `tests/test_slug.py`,
  `pyproject.toml`, `quickly.json`, `README.md`, `CHANGELOG.md`, and `.gitignore`.

Steps, one commit each:

1. Let `package`, `release`, and `share` build a library without a launcher when
   `[tool.quickly.debian]` has `library = true`. The Debian package is named
   `python3-<package>`. A missing entry point stays an error for other projects.
2. Add the template. Make `run` explain that the project has no program to start.
3. Add the `module` and `test` snippets for it.
4. Update the guides, the Finnish plan, and CI.

`i18n`, `tutorial`, and publishing to PyPI are not part of this template.

Completion criteria:

- The generated library's own tests pass.
- `import <pkg>` works from the installed `.deb` and after `pip install`.
- The other templates behave as before.

### 22.3: Project upgrade

**Status: Complete**

`quickly upgrade` brings later template fixes into an existing project and keeps the
user's own changes.

- `--dry-run` shows the plan, `--diff` adds the changed lines, `--yes` skips the
  question, and `--merge` writes conflicts with Git-style markers.
- Each file is compared in three versions: the original template, the new template, and
  the user's file. Unchanged files are replaced, separate changes are merged, and
  overlapping changes are conflicts. Without `--merge`, a conflict stops the upgrade
  before anything is written.
- Files the user deleted stay deleted. New template files are added unless a file with
  that name exists.
- `LICENSE`, `CHANGELOG.md`, translations, added files, and the application's version,
  ID, and license are never changed.
- The project must be in Git without unsaved changes. Quickly does not commit.
- Merged Python, UI, JSON, and TOML files are checked before writing, and a failed
  upgrade restores every file.

Template revision 4 of `ubuntu-application` has had several contents. Quickly stores
the earlier contents and finds the best match for a project. A slightly wrong match can
miss a fix or cause a needless conflict, but it never overwrites the user's change.

Steps, one commit each:

1. Store the template history, move `ubuntu-application` to revision 5, and add a test
   that rejects template changes without a new revision.
2. Add the comparison with `--dry-run` and `--diff`.
3. Add writing, confirmation, `--merge`, and rollback.
4. Update the guides, CI, and the plans.

Not supported at first: revisions 1 and 2 and projects without a revision (they use the
flat layout), and custom templates (their history is not stored).

### 22.4: Automatic wiring and more snippets

**Status: Complete**

Decisions made during implementation:

- The marker for application code is `# quickly:startup`, not `# quickly:actions`, because
  snippets add more than actions there.
- The wiring of one snippet is done completely or not at all. `unless` in an operation
  stops it when the user already has code that would clash.
- Older projects get the markers with `quickly upgrade` (`ubuntu-application` revision 6,
  the other templates revision 2).
- The application stays running in the background only while a panel shows its icon.

Phase 22.1 left the wiring to the user and did not cover every criterion. This phase
completes it.

- **Preview:** `add --dry-run` lists what would be created, updated, skipped, and what
  conflicts, instead of stopping at the first problem. JSON has the same list.
- **Manifest:** `operations` insert lines at a marker, `requires` names files that must
  exist, and `vars` defines values the user can set with `--set NAME=VALUE`.
- **Wiring:** templates get markers such as `# quickly:actions`. A snippet adds its lines
  before the marker. If a file or marker is missing, or the result would not be valid, no
  existing file is changed and the instructions are shown as before. `--no-wire` always
  shows the instructions.
- **Wired snippets:** `window`, `dialog`, and `preferences` get a menu item, `command`
  joins the command list, and the library's `module` becomes public. `about`, `test`,
  `open-link`, and the applications' `module` have nothing to wire: new projects already
  show the About dialog, and the others are called from the user's own code.
- **New snippets for `ubuntu-application`:**
  - `treeview NAME`: a window with a sortable, searchable table (`Gtk.ColumnView`, since
    `Gtk.TreeView` is deprecated).
  - `help-guide`: help pages in Mallard format, opened in Yelp with F1.
  - `desktop-entry`: a comment, search words, and window matching for the `.desktop` file.
  - `autostart`: a menu item that starts the application at login.
  - `indicator`: a panel icon with a menu. It uses the StatusNotifierItem D-Bus interface
    directly, because the AppIndicator libraries need GTK 3.

Steps, one commit each: preview and missing tests; manifest and wiring; wiring of the
current snippets; `treeview` and `help-guide`; `desktop-entry`, `autostart`, and
`indicator`; guides, manual pages, and CI.

Completion criteria:

- Every wired snippet works in a new project without editing any file by hand.
- An addition to a project without markers changes no existing source file and shows
  instructions.
- A failed or repeated addition leaves the project as it was, in text and JSON mode.

Completion criteria for Phase 22:

- New snippets/templates are bundled, documented, and covered by tests.
- `quickly add` lists/selects the expanded snippet set.
- `quickly upgrade` has a defined compatibility and safety contract.

## Deferred items

These were postponed or left optional in completed phases. None is scheduled; move an
item into a phase of its own before starting it.

- `quickly i18n update` for extracting and merging translations. The steps are
  documented for manual use (Phase 16.2).
- Translations of Quickly's own command-line messages (Phase 12).
- PyPI and Flatpak distribution of Quickly (Phase 8).
- `mypy` checks, once type annotations are maintained (Phase 18.5).
- `quickly upgrade` for template revisions 1 and 2, projects without a revision, and
  custom templates (Phase 22.3).

## Out of scope for the initial plan

- Restoring the historical Bazaar integration. Phase 7 covers the Git-based
  `quickly save` command.
- Restoring the historical Ubuntu Software Center upload workflow.
- Publishing targets beyond Launchpad PPA in Phase 6.
- An `ubuntu-touch` template. See Phase 22.2.

## License boundary for contributors

Quickly's implementation and project-owned template sources use
GPL-3.0-or-later. Template source files carry a notice that is removed when
Quickly emits them. The separate [template output permission](../../../quickly/TEMPLATE-LICENSE)
allows emitted project-owned portions to be distributed under the project
owner's chosen terms. Preserve third-party notices and their terms.

Generated projects have no license by default. When a user selects a license,
generated source and UI files receive that identifier. Quickly's own copyright
and license notices must never be copied into generated files. Keep
`debian/copyright` and the generation checks aligned with this boundary.
