# Guided tutorial

Run `quickly tutorial` from any directory to create and explore a sample GTK 4
application. No existing Quickly project is needed.

```sh
quickly tutorial
```

The tutorial asks for a parent directory, project name, and license. Press Enter
to use the defaults. The default project is created in a new directory under
the system temporary directory, with no license selected. The tutorial does not
initialize Git. To supply the choices directly, use the options below.

```sh
quickly tutorial --dir ~/Projects --name my-app --license MIT
```

`--dir` is the parent directory, and `--name` is the new project directory name.
Use `--license none` to leave the project without a license. The available SPDX
identifiers are shown in `quickly tutorial --help`.

The tutorial is interactive and does not accept `--json`. It returns an error
before prompting or creating files. Use `quickly new` for noninteractive
creation and see the [JSON guide](json.md).

## Navigate the steps

Press Enter to continue, `b` to go back, or `q` to quit. The tutorial explains
where to find the application code and UI and suggests a small change. Edit
and save the files in your own editor. On the run step, press `r` to start the
application and close its window to return to the tutorial. GTK 4 and Python's
`gi` module are required to run it. See [installation](installation.md).

Press `c` at any step to copy the project into an existing directory. The
copy uses the project name and refuses to overwrite an existing destination.
The original project is kept on exit. Temporary directories may be cleared by
the operating system, so copy the project to a lasting location if you want to
keep it.
