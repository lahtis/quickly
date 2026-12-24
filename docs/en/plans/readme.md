# Quickly development plan

This plan prioritizes improvements to Quickly, a GTK 4 and Python project
generator. Start with the phase marked **Next** and update its status when the
work is completed or reprioritized.

## Phase 1: guided tutorial

**Status: Next**

Add a `quickly tutorial` command for users who may not have an existing Quickly
project. The tutorial must create a project either in a temporary location or
in a location chosen by the user.

Proposed behavior:

- By default, create a clearly named tutorial project in a temporary directory.
- Allow the user to choose a destination directory and project name.
- Explain each step and guide the user through exploring the project, editing
  code or the UI, and running the application.
- Explain the optional project license choice and the boundary between Quickly
  and generated code.
- Never silently delete tutorial work. Before removing a temporary project,
  offer the user a way to keep it or copy it to a chosen location.

Completion criteria:

- The tutorial works when the user has no existing project.
- The user can choose where a project is created, or use the temporary default.
- Existing files are never overwritten and tutorial changes are not silently
  discarded.
- CLI help and English documentation explain both location options.

## Phase 2: configurable Debian packaging

**Status: Planned**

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

## Phase 3: template-based `quickly add` features

**Status: Planned**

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

## Phase 4: editor convenience

**Status: Planned**

Add `quickly edit` as a small convenience command that opens the current
project's source files in the user's editor. Respect the `EDITOR`
environment variable. Parse it safely, report a clear error if it is missing
or unusable, and avoid silently falling back to a hard-coded editor.

Completion criteria:

- The command works from a project directory or its subdirectories.
- It opens the project source files with the configured editor.
- Missing or invalid editor configuration produces actionable help.

## Phase 5: release workflow

**Status: Planned**

After package metadata and version handling are reliable, consider a local
`quickly release` command that prepares a release package and source archive
and creates a Git tag after the user reviews the release details.

Keep the first release workflow independent of a hosting service. Add
publishing integration only after selecting and documenting a current release
target and its authentication flow.

## Out of scope for the initial plan

- Recreating Bazaar-based `quickly save` when Git already provides commit and
  status commands.
- Restoring the historical Launchpad, PPA, or Ubuntu Software Center upload
  workflow without a current supported publishing target.
- Adding every optional window and localization file to every generated app.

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
