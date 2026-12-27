# Quickly 1.0.1

Fix a packaging test that depended on global Git maintainer configuration and
could fail in clean build environments such as Launchpad PPA builders.

## Fixes

- Make package JSON tests independent of global Git `user.name`/`user.email`
  configuration.

## Installation

Download `quickly_1.0.1-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_1.0.1-1_all.deb
quickly --version
```

# Quickly 1.0.0

Stabilize the Quickly 1.0 CLI/JSON contract and harden release and template
workflows. This release also adds multi-series PPA sharing, translated man
pages, a full Finnish documentation set, and stronger CI checks.

## Highlights

- Lock the documented JSON/CLI contract and improve structured error handling.
- Support multiple Ubuntu series in one `quickly share ppa` run with
  per-series default versioning.
- Add translated man pages and a full Finnish `docs/fi/` documentation set.
- Harden template/path handling and add real Debian integration smoke checks.
- Run `ruff` and `coverage` in CI alongside the canonical `unittest` suite.

## Installation

Download `quickly_1.0.0-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_1.0.0-1_all.deb
quickly --version
```

# Quickly 0.3.0

Default generated `ubuntu-application` projects to a `src/` layout, add a
default About dialog with a gettext localization scaffold, and add
`quickly i18n compile` for building locale catalogs.

## Installation

Download `quickly_0.3.0-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_0.3.0-1_all.deb
quickly --version
```

# Quickly 0.1.2

Refresh Debian installation instructions, CI documentation and release
changelogs. This package retains the post-installation and terminal interrupt
fixes introduced in 0.1.1.

## Installation

Download `quickly_0.1.2-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_0.1.2-1_all.deb
quickly --version
```

## Quickly 0.1.1

Fixes Debian installation by excluding template data from Python
byte-compilation. Terminal interrupts now stop running applications.

### Installation

Download `quickly_0.1.1-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_0.1.1-1_all.deb
quickly --version
```

## Quickly 0.1.0

Initial Debian package for the modern Quickly project generator.

### Highlights

- Create GTK 4 Python projects from the bundled Ubuntu application template.
- Add windows and About dialogs, edit sources, run applications and save Git
  commits.
- Select project licenses independently of Quickly's GPL-3.0-or-later license.
- Build Debian packages and prepare local releases or Launchpad PPA uploads
  for generated projects.
- Use custom templates from `~/.config/quickly/templates/` and request
  structured output with `--json`.
- Read the command manual with `man quickly`.

### Installation

Download `quickly_0.1.0-1_all.deb` from the release assets and run

```bash
sudo apt install ./quickly_0.1.0-1_all.deb
quickly --version
```

GTK application execution requires PyGObject and GTK 4. Cambalache is optional
for UI editing. The package is unsigned and has architecture `all`.
