# Quickly development plan

This plan identifies the next practical improvements for Quickly, a GTK 4 and
Python project generator. Work through the phases in order unless the project
owner changes the priority.

## Next phase: guided tutorial

**Status: Next**

Add a `quickly tutorial` command that guides a new user through creating,
opening, changing, and running a generated application. Keep the tutorial
aligned with the existing `ubuntu-application` template and command names.

Completion criteria:

- The tutorial is available from the CLI and has a clear way to continue, go
  back, or exit.
- It guides the user through `new`, `design` or the UI file, a small code
  change, and `run`.
- It does not overwrite project files or make external changes without the
  user's explicit action.
- The command help and English documentation describe the tutorial.

## Phase 2: improve Debian packaging

**Status: Planned**

Make generated application packages more reliable and easier to release before
adding upload or publishing integrations.

Scope to consider:

- Read package metadata and dependencies from project configuration instead of
  relying on fixed values.
- Add a clear project version and changelog workflow.
- Support building a source archive alongside the `.deb` package.
- Check that the generated package contains the application files, desktop
  entry, license, and required runtime metadata.

Completion criteria:

- A generated project can configure its package metadata without editing
  Quickly's implementation.
- Package output includes an identifiable version and license.
- Local package creation remains usable without an account on a hosting
  service.

## Phase 3: optional application features

**Status: Planned**

Add common application pieces only when requested, rather than adding every
feature to every generated project.

Potential `quickly add` pieces:

- About dialog or page.
- Preferences window or page.
- Translation and localization starter files.

Completion criteria:

- Each piece can be added independently to a compatible generated project.
- Generated files follow the existing template naming and rendering rules.
- The command reports created files and gives a short integration example.

## Phase 4: editor convenience

**Status: Planned**

Consider a `quickly edit` command that opens the project in the user's selected
editor. It should respect the `EDITOR` environment variable and provide a clear
error if no usable editor is configured. Keep this phase small and optional;
users can already use any editor directly.

## Phase 5: release workflow

**Status: Planned**

After package metadata and version handling are reliable, consider a local
`quickly release` command that prepares a release package and source archive
and creates a Git tag after the user reviews the release details.

The first release workflow should not depend on a specific hosting service.
Add publishing integrations only after choosing and documenting a current
release target and its authentication flow.

## Out of scope for the initial plan

- Recreating Bazaar-based `quickly save` when Git already provides commit and
  status commands.
- Restoring the historical Launchpad, PPA, or Ubuntu Software Center upload
  workflow without a current supported publishing target.
- Adding all optional windows and localization files to every generated app.
