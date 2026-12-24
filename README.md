# Quickly

Quickly creates GTK 4 Python application projects from templates. It can run an
application, open its UI in Cambalache, edit source files, add template-based
windows and About dialogs, save Git commits, select a project license, build Debian packages,
prepare local releases, and publish source packages to Launchpad PPAs.

## Quick start

```sh
pip install -e .
quickly new ubuntu-application my-app
cd my-app
quickly run
```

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
- [Commands](docs/en/commands.md)
- [Guided tutorial](docs/en/tutorial.md)
- [Templates and generated projects](docs/en/templates.md)
- [Git and project creation](docs/en/git.md)
- [Debian packaging](docs/en/packaging.md)
- [Local releases](docs/en/releases.md)
- [Launchpad PPA publishing](docs/en/ppa.md)
- [JSON output](docs/en/json.md)
- [Continuous integration](docs/en/ci.md)
- [Project licenses](docs/en/licenses.md)

## Project status

Implemented commands: `new`, `tutorial`, `run`, `design`, `edit`, `add window`,
`add about`, `save`, `package`, `release`, `share`, and `license`. The bundled template is
`ubuntu-application`.

## Licensing

Quickly itself is licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
Quickly is GPLv3. Generated projects are your own and may be licensed under any terms.
Generated projects have no default license. Choose terms for your project,
including proprietary terms if desired. The project-owned template material
may be distributed under those terms under the [template output permission](quickly/TEMPLATE-LICENSE).
