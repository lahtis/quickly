# Quickly

Quickly creates GTK 4 applications, command-line programs, and libraries in Python from
templates. It can run an application, open its UI in Cambalache, edit source files, save
Git commits, select a project license, build Debian packages, prepare local releases, and
publish source packages to Launchpad PPAs.

`quickly add` adds ready-made pieces and connects them to the application: windows,
dialogs, tables, preferences, help pages, a panel icon, start at login, commands, modules,
and tests. `quickly upgrade` brings later template fixes into a project, and `quickly i18n`
keeps its translations up to date.

## Install

### Ubuntu and Linux Mint 22 (recommended)

The Launchpad PPA also provides automatic updates

```bash
sudo add-apt-repository ppa:lahtis/quickly
sudo apt update
sudo apt install quickly
quickly --version
man quickly
```

### Debian, LMDE, and Linux Mint 21

Download the `quickly_<version>-1_all.deb` asset from
[Codeberg Releases](https://codeberg.org/lahtis/quickly/releases). The same file is for
Debian 12 and 13, LMDE 6 and 7, and Linux Mint 21. Open a terminal in the download
directory and run

```bash
sudo apt install ./quickly_<version>-1_all.deb
quickly --version
man quickly
```

GTK application execution requires PyGObject and GTK 4. Cambalache is
optional for UI editing.

## Quick start

After installation, create and run a project

```bash
quickly new ubuntu-application my-app
cd my-app
quickly add window notes
quickly run
```

The new window is in the application's menu. Run `quickly add` to list the other pieces.

A command-line program works the same way

```bash
quickly new ubuntu-cli my-tool
cd my-tool
quickly add command say-hello
quickly run -- say-hello
```

## Install from source

For development, or while a release package is unavailable

```bash
git clone https://codeberg.org/lahtis/quickly.git
cd quickly
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install .
```

The [PyPI package named quickly](https://pypi.org/project/quickly/) is a
different project. See the
[installation guide](docs/en/installation.md) for development and GTK requirements.

Use `quickly --help` to list commands, `quickly --version` for the version, and
`quickly --about` for the version and developer.
Use `--json` for [machine-readable results](docs/en/json.md).
The interactive tutorial does not support JSON; use `quickly new` for
noninteractive project creation.
Local releases and PPA uploads require a clean Git working tree.
Their errors list changed paths and suggest commit or stash commands.

Run `quickly tutorial` for a guided introduction that creates a sample project.

## Documentation

- [Installation](docs/en/installation.md)
- [Quickly release notes](docs/en/release-notes.md)
- [Maintainer release guide](docs/en/quickly-release.md)
- Manual page available with `man quickly` after installation.
- [Commands](docs/en/commands.md)
- [Guided tutorial](docs/en/tutorial.md)
- [Templates and generated projects](docs/en/templates.md)
- [Localization](docs/en/localization.md)
- [Custom template collections](docs/en/custom-templates.md)
- [Versions and project compatibility](docs/en/compatibility.md)
- [Git and project creation](docs/en/git.md)
- [Debian packaging](docs/en/packaging.md)
- [Local releases](docs/en/releases.md)
- [Launchpad PPA publishing](docs/en/ppa.md)
- [JSON output](docs/en/json.md)
- [Continuous integration](docs/en/ci.md)
- [Project licenses](docs/en/licenses.md)
- [Feedback and bug reports](docs/en/feedback.md)

## Project status

Implemented commands: `new`, `tutorial`, `run`, `design`, `edit`, `add`,
`snippet list`, `i18n update`, `i18n compile`, `save`, `package`, `release`,
`share`, `license`, and `upgrade`. The bundled templates are `ubuntu-application`
(GTK 4), `ubuntu-cli` (command line), and `python-library`.

## Licensing

Quickly itself is licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
Quickly is GPLv3. Generated projects are your own and may be licensed under any terms.
Generated projects have no default license. Choose terms for your project,
including proprietary terms if desired. The project-owned template material
may be distributed under those terms under the [template output permission](quickly/TEMPLATE-LICENSE).
