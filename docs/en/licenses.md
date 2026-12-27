# Licensing

## Quickly and generated projects

Quickly itself is licensed under GPL-3.0-or-later. Running Quickly does not
automatically place the generated project under the GPL. GPLv3 section 2
covers output only when its content constitutes a covered work.

Quickly grants a separate [template output permission](../../quickly/TEMPLATE-LICENSE)
for project-owned template and snippet material. It allows that material to be
used, modified, and distributed under the terms you choose for your project,
including proprietary terms. Third-party material retains its own terms.

## Choose a project license

New projects have no license selected by default. Choose terms for your own
project before distributing it. To select a supported SPDX identifier at
creation time:

```sh
quickly new ubuntu-application my-app --license MIT
```

Quickly writes `LICENSE`, records the identifier in `quickly.json`, and updates
the project metadata and managed license section of the README. Source and UI
files generated with a selected license receive an SPDX notice. To select a
license later, run this inside the project:

```sh
quickly license MIT
```

Changing the license updates notices previously inserted by Quickly. Review
existing files and third-party notices when choosing terms for an existing
project.

Use `quickly new --help` to see IDs available on the current system. License
texts are read from `/usr/share/common-licenses` on Debian-based systems; MIT,
ISC, BSD-2-Clause, and BSD-3-Clause texts are included in Quickly. For these four, Quickly
fills in the current year and the `author` value from `quickly.json`:

```sh
quickly new ubuntu-application my-app --license MIT --author "Your Name"
```

Without an author, the `[fullname]` placeholder stays in `LICENSE` and Quickly
prints a reminder. Set `author` in `quickly.json` and run `quickly license`
again, or edit `LICENSE`. Selecting a license rewrites the whole `LICENSE` file.

The license is written to `pyproject.toml` as an SPDX string, such as
`license = "MIT"`. Building a Python package with it needs setuptools 77.0.3 or
newer; Quickly raises the generated build requirement to match. `quickly package`
does not use setuptools.

Review the copyright line before distributing a project.
