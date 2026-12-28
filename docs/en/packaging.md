# Debian packaging

Run `quickly package` from a generated project or one of its subdirectories.
The command builds a binary `.deb` in `dist/` using `dpkg-deb`.

```sh
quickly package --maintainer 'Name <email@example.com>'
quickly package --source
```

`--source` also creates a `.tar.gz` source archive in `dist/`. This archive
contains the project files and is not a Debian `.dsc` source package.
The maintainer is taken from `--maintainer`, then the project configuration,
then Git's `user.name` and `user.email`. Set one of these when Git has no identity.

## Project configuration

The project name, version, short description, license metadata, and entry
point come from `[project]` in `pyproject.toml`. The entry point must have the same
name as the project. Put it in `[project.gui-scripts]` for a graphical application or
in `[project.scripts]` for a command-line program. A library has no entry point: set
`library = true` in `[tool.quickly.debian]`, and the package is named
`python3-<package>`, as is usual in Debian. Set Debian package fields in `[tool.quickly.debian]`.

```toml
[tool.quickly.debian]
long-description = "A GTK 4 application for organizing notes."
depends = ["python3 (>= 3.10)", "python3-gi", "gir1.2-gtk-4.0"]
section = "utils"
priority = "optional"
architecture = "all"
distribution = "unstable"
changelog = "CHANGELOG.md"
desktop-file = "my-app.desktop"
source-exclude = [".env", ".env.*"]
# Optional
maintainer = "Name <email@example.com>"
copyright = "2026 Name"
```

`depends` contains Debian package relationships. Python dependencies in
`[project.dependencies]` use a different naming system and are not converted
automatically. Add the Debian packages required at runtime to `depends`.
`quickly add help-guide` adds `yelp` there itself.
`desktop-file` and `changelog` are optional paths relative to the project root.
The copyright field can describe the project's copyright holders. If omitted,
Quickly uses names from `project.authors`, or directs readers to the source files.

Select a project license with `quickly license SPDX` or `quickly new --license`.
The package includes the license file when present and a copyright document.
A project with no selected license remains unlicensed.

For [PPA publishing](ppa.md), Quickly generates a Debian source package using
`3.0 (quilt)`. Separate `debian/patches/` files are not expected because
the packaging is generated directly from project metadata.

## Versions and changelog

Update `project.version` before building a release. In the configured Markdown
changelog, add a `## VERSION` section matching that version, or use
`## Unreleased` for a local build. A heading such as `## [1.2.0] - 2026-12-24`
is also accepted. Quickly uses the matching section, falling back to
`Unreleased`, to create the packaged changelog.

Source archives omit Git metadata, virtual environments, build output, Python
caches, and paths matching `source-exclude`. Review the archive before sharing
it and add project-specific exclusions as needed.

Projects created before this configuration was introduced need a
`[tool.quickly.debian]` table in `pyproject.toml`. Copy the example and adjust
its fields to match the application.
