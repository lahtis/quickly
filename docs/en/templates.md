# Templates and generated projects

## Available templates

Use `quickly new --help` for the creation options. The bundled template is
`ubuntu-application`.

```sh
quickly new ubuntu-application my-app
```

The project name is converted into a Python package name and display title.
Quickly creates the application package, GTK Builder UI, desktop entry,
`README.md`, `pyproject.toml`, `quickly.json`, and `.gitignore`. A `LICENSE`
file is added when a project license is selected.
It initializes a Git repository unless `--no-git` is supplied.

## Add a window

```sh
quickly add window settings
```

This creates a window module and a matching UI file under the application's
package. Quickly prints an example of how to open the new window. Add that code
to the application yourself.

## Project metadata

`quickly.json` stores the selected template, project name, Python package name,
and, when selected, the license identifier. The project's Python package version is defined in its
`pyproject.toml`; generated projects do not inherit Quickly's own developer
metadata.
