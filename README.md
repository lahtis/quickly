# Quickly

Quickly creates GTK 4 Python application projects from templates. It can run an
application, open its UI in Cambalache, add template-based windows, select a
project license, and build a Debian package.

## Quick start

```sh
pip install -e .
quickly new ubuntu-application my-app
cd my-app
quickly run
```

Use `quickly --help` to list commands, `quickly --version` for the version, and
`quickly --about` for the version and developer.

## Documentation

- [Installation](docs/en/installation.md)
- [Commands](docs/en/commands.md)
- [Templates and generated projects](docs/en/templates.md)
- [Project licenses](docs/en/licenses.md)

## Project status

Implemented commands: `new`, `run`, `design`, `add window`, `package`, and
`license`. The bundled template is `ubuntu-application`.

## Licensing

Quickly itself is licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
Quickly is GPLv3. Generated projects are your own and may be licensed under any terms.
Generated projects have no default license. Choose terms for your project,
including proprietary terms if desired. The project-owned template material
may be distributed under those terms under the [template output permission](quickly/TEMPLATE-LICENSE).
