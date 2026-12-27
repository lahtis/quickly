# Templates and generated projects

## Available templates

Use `quickly new --help` for the creation options. The bundled templates are:

- `ubuntu-application`: a GTK 4 application with a window.
- `ubuntu-cli`: a command-line program that needs only Python.
- `python-library`: a library that other Python programs import.

You can also configure [custom template collections](custom-templates.md).

## Create a graphical application

```sh
quickly new ubuntu-application my-app
```

The project name is converted into a Python package name and display title.
Quickly creates the application package under `src/<package>/`, GTK Builder UI,
desktop entry, `README.md`, `pyproject.toml`, `quickly.json`, `.gitignore`, and
a `po/` directory for gettext translations. The default app includes a main
window and an About dialog. A `LICENSE` file is added when a project license is
selected.
It initializes and verifies a Git repository unless `--no-git` is supplied.
The repository starts without commits. See the [Git guide](git.md) for
initialization and first-commit instructions.

## Create a command-line program

```sh
quickly new ubuntu-cli my-tool
cd my-tool
quickly run -- count README.md
```

The working example counts lines, words, and characters in files or standard input:

```sh
my-tool count notes.txt
cat notes.txt | my-tool count
my-tool count --json notes.txt
```

Commands and messages are in `src/<package>/cli.py`, the logic is in `core.py`, and
`tests/test_cli.py` has tests that pass from the start. Errors go to standard error.
The exit code is 0 for success, 1 when a file cannot be read, and 2 for wrong usage.

`quickly run` starts the program in the project directory, so relative file names are
looked up there, even when you call it from a subdirectory. `quickly package` builds a
`.deb` that depends only on Python. The template has no translation files, so
`quickly i18n` does not apply to it.

Add your own commands and logic with the snippets of this template:

```sh
quickly add command say-hello
quickly add module task-list
```

The command file has its own options and a function that does the work. Quickly prints
the two lines to add to `cli.py`. The module holds a small working class for logic
without printing.

## Create a library

```sh
quickly new python-library my-lib
cd my-lib
python3 -m unittest discover -s tests
```

The working example turns text into names for addresses and files:

```python
from my_lib import make_slug

make_slug("Hyvää päivää!")  # "hyvaa-paivaa"
```

`src/<package>/__init__.py` lists the public functions, and `py.typed` tells type
checkers that the library has type hints. Install it for your own programs with
`python3 -m pip install /path/to/my-lib`, or build a Debian package named
`python3-my-lib` with `quickly package`.

A library has no program or user interface, so `quickly run` and `quickly design` only
explain that. `quickly i18n` does not apply to it either.

Add modules and their tests with the snippets of this template:

```sh
quickly add module task-list
quickly add test task-list
```

Quickly prints the line that makes the new class public. The test checks that the module
can be imported and that its public functions and classes are documented. Add your own tests to
the same file.

## Snippets for graphical applications

The sections below describe the snippets of `ubuntu-application`.

## Add a window

```sh
quickly add window settings
```

This creates a window module and a matching UI file under the application's
package. Quickly prints an example of how to open the new window. Add that code
to the application yourself.

## Localization

New projects include a gettext scaffold (`po/` and `src/<package>/i18n.py`).
See [Localization](localization.md) for the domain name and translation
workflow.

## Add an About dialog

```sh
quickly add about
```

This creates `about.py` and `ui/about.ui` in the application package. The
dialog displays the application name and the package's `__version__`. Connect
it to a menu or button in your window code.

```python
from .about import create_about_dialog

create_about_dialog(self).present()
```

## Add preferences

```sh
quickly add preferences
```

This creates `settings.py`, `preferences.py`, and `ui/preferences.ui`. The window has
one working example, a dark mode switch. Changes apply at once and are saved in
`~/.config/<project>/settings.json` (or under `XDG_CONFIG_HOME`). Call
`apply_preferences()` when the application starts to restore them.

## Add a test

```sh
quickly add test
python3 -m unittest discover -s tests
```

This creates `tests/test_app.py`. It checks that every UI file is valid and that every
module can be imported. The import check is skipped when GTK 4 is not installed.

## Open links

```sh
quickly add open-link
```

This creates `links.py`. `open_link(uri, parent=window)` opens `http`, `https`, and
`mailto` links in the user's default application and returns whether that worked.
Other link types raise `ValueError`, so a link from outside cannot open local files.

## Add a dialog or a module

```sh
quickly add dialog rename-item
quickly add module task-list
```

The dialog asks for one line of text and emits `accepted` with the answer. Enter
accepts, and Escape or Cancel closes it. The module holds a small working class for
application logic without GTK. Replace the example with your own code.

## Rules for additions

Additions use the project's selected license, if any. Existing files are
never overwritten. The bundled template does not include optional features
until they are requested.

## Feature snippets

Quickly discovers features in `quickly/snippets/<template>/<feature>/`.
Files and directories use the same `{{pkg}}` path substitution and
`$name`-style text substitutions as project templates. Named features such
as `window` also receive `$item`, `$item_class`, and `$item_title`.
Include the template source notice on project-owned snippets so it is removed
when rendered. Preserve third-party notices and terms. Add tests for generated
files and collisions when introducing a feature.

## Project metadata

`quickly.json` stores the selected template, project name, Python package name,
application ID, and, when selected, the license identifier. New projects also record the
generator, schema, and template versions. See [Versions and project compatibility](compatibility.md).
The project's Python package version is defined in its
`pyproject.toml`; generated projects do not inherit Quickly's own developer
metadata.
