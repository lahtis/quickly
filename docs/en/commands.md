# Command reference

Run `quickly --help` to see the available commands.

## Global options

- `quickly --help` prints command help.
- `quickly --version` prints the Quickly version.
- `quickly --about` prints the version and developer.
- `--json` requests a structured result. See the [JSON guide](json.md) for
  fields, exit codes, and interactive command restrictions.

## Create a project

Use `quickly tutorial [--dir PATH] [--name NAME] [--license SPDX]` for a
guided introduction. It can create a project without an existing project.
See the [tutorial guide](tutorial.md) for navigation and storage options.

```sh
quickly new ubuntu-application my-app [--dir PATH] [--no-git] [--license SPDX]
    [--author NAME] [--website URL] [--description TEXT] [--app-id ID]
```

The project name must start with a lowercase letter and contain lowercase
letters, digits, hyphens, or underscores. It needs at least two characters.
Python reserved words such as `class`, and names of Python modules the application
needs, such as `signal` or `gi`, are rejected. `--dir` selects the parent directory
and defaults to the current directory. Git is initialized by default; pass
`--no-git` to skip that step. Quickly checks that Git initialization succeeded.
If initialization fails after generation, the project files remain on disk.
Use `git init` in the project directory to retry. `--license` selects a supported SPDX license ID.
Without it, the project has no license selected. Use `--license none` to make
that choice explicit.
`--author`, `--website`, and `--description` are stored in `quickly.json` and
shown in the About dialog. The description is also the short package description
in `pyproject.toml`. Each must be a single line; quotes and other special
characters are escaped in the generated files.
`--app-id` sets the application ID, for example `com.example.MyApp`. Use a domain
you control. The default, `org.example.<Name>`, is only a placeholder; choose your
own ID before publishing the application.
See the [Git guide](git.md) for initialization errors and the first commit.

## Work with a project

Run these commands from inside a Quickly project or one of its subdirectories:

- `quickly run [-- APP_ARGS...]` starts the application with Python.
  In a project without a program, such as `python-library`, it says so and shows how to
  run the tests.
- `quickly edit` opens Python and GTK UI source files in the command specified
  by `EDITOR`. For example, run `EDITOR="code --wait" quickly edit` if
  Visual Studio Code is installed. Quoted arguments are supported. The command
  runs without a shell and returns the editor's exit code. Hidden directories,
  build outputs, and Python cache directories are skipped.
- `quickly save "MESSAGE"` stages project changes and creates a Git commit.
  It requires an existing repository and never pushes. See the [Git guide](git.md)
  for staging behavior and error recovery.
- `quickly design` opens the project in Cambalache. It searches the project
  directory and its subdirectories for `.cmb` files, preferring the closest
  file and then alphabetical path order. If none exists, Quickly prints
  instructions for creating one with the generated UI file. It looks for
  `main.ui` in the usual package location and then in subdirectories.
  In a project without a user interface, such as `ubuntu-cli`, it says so and stops.
- `quickly add` (or `quickly add --list`) lists available snippets for the
  current project template. `quickly add KIND --help` shows the files a snippet
  creates and how to use them. Add `--dry-run` to any addition to see the files it would
  create or update, and any conflicts, without writing them. If an addition fails, Quickly
  restores the project.
- `quickly add` connects a new piece to the application by inserting lines at markers such
  as `# quickly:startup`. If a marker is missing, it leaves your source files alone and
  prints the lines for you to add. `--no-wire` always does that. `--set NAME=VALUE` sets a
  value that `quickly add KIND --help` lists. See
  [How snippets connect themselves](templates.md#how-snippets-connect-themselves).
- `quickly snippet list` lists available snippets for the current project template.
- `quickly add window NAME` creates a window class and GtkBuilder UI file from
  the template snippet and adds a menu item that opens it. The new files are also listed
  in `po/POTFILES.in` for translation.
- `quickly add about` creates an About dialog module and UI file. New
  `ubuntu-application` projects already include an About dialog by default;
  this command is mainly for older projects that do not have one. It prints
  an example for opening the dialog and refuses to overwrite existing files.
- `quickly add preferences`, `add dialog NAME`, `add treeview NAME`, `add help-guide`,
  `add autostart`, `add indicator`, `add desktop-entry`, `add open-link`, `add test`, and
  `add module NAME` are described in [Templates and generated projects](templates.md).
- `quickly add command NAME` and `add module NAME` are the snippets for `ubuntu-cli`
  projects, and `add module NAME` and `add test NAME` for `python-library` projects.
- `quickly upgrade [--dry-run] [--diff] [--yes] [--merge]` brings later template fixes
  into the project and keeps your changes. See
  [Upgrade a project](compatibility.md#upgrade-a-project).
- `quickly license SPDX` changes the project's `LICENSE` file and updates its
  `quickly.json` license identifier, managed README notice, and package
  metadata. It updates source notices previously inserted by Quickly.
- `quickly package [--maintainer 'Name <email>'] [--source]` builds a `.deb`
  file under `dist/`. `--source` also creates a source archive. See the
  [packaging guide](packaging.md) for project configuration and maintainer
  selection.
- `quickly release [--dry-run] [--yes] [--tag NAME] [--maintainer 'Name <email>']`
  previews or creates local release artifacts and an annotated Git tag.
  See the [release guide](releases.md) for requirements and confirmation.
- `quickly share ppa [--dry-run] [--yes]` prepares and uploads a source package
  to a configured Launchpad PPA. `quickly share --ppa` is equivalent.
  `--distribution` accepts one or more comma-separated Ubuntu series. `--signing-key` and
  `--package-version` override the configured key and version. See the
  [PPA guide](ppa.md) for configuration, signing, and recovery.
- `quickly i18n update [--lang LANG] [--dry-run]` collects the texts of the files in
  `po/POTFILES.in` into the `.po` file of each language and keeps finished translations.
  `--lang` updates one language or starts a new one.
- `quickly i18n compile [--lang LANG] [--dry-run]` compiles `po/<lang>.po` files
  into `po/locale/<lang>/LC_MESSAGES/<domain>.mo`. See the
  [localization guide](localization.md).

# Interrupting an application

Press `Ctrl+C` in the terminal running `quickly run` to interrupt the
application. Quickly waits briefly for it to exit and terminates it if it
does not respond. An interrupted command returns exit status 130.
New Ubuntu application projects also handle `SIGINT` in their GTK event
loop. Existing projects are unchanged and can add their own handler if needed.

# Common recovery notes

- Missing tools: install the reported tool (`git`, `msgfmt`/gettext, `dpkg-deb`,
  `dput`) and rerun the command.
- Missing Git identity: configure `user.name`/`user.email` (global or
  repository-local) and retry the commit.
- Dirty working tree before release/share: commit or stash changes first.
- Failed PPA upload/build: inspect artifacts under `dist/ppa/`, fix the reported
  issue, and retry; do not reuse a conflicting version for a new upload.
- JSON mode: errors return `status: "error"` with a message and a nonzero exit
  code; see the [JSON guide](json.md).
