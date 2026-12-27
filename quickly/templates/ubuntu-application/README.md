<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<!-- Quickly template source. Emitted files use the selected project license, if any. -->
# $title

A GTK 4 application created with Quickly.

## License

<!-- quickly:license:start -->
No project license has been selected. Choose terms for your project before
distributing it.
<!-- quickly:license:end -->

## Requirements

On Ubuntu:

    sudo apt install python3-gi gir1.2-gtk-4.0

## Run

    quickly run

Or directly:

    PYTHONPATH=src python3 -m $pkg

## Layout

- `src/$pkg/app.py` - application setup
- `src/$pkg/window.py` - main window code
- `src/$pkg/about.py` - about dialog
- `src/$pkg/i18n.py` - gettext localization setup
- `src/$pkg/ui/main.ui` - the user interface (GtkBuilder XML, editable with Cambalache)
- `src/$pkg/ui/about.ui` - about dialog UI
- `po/` - gettext translation files (`POTFILES.in`, `LINGUAS`)

Lines such as `# quickly:startup` mark where `quickly add` inserts code. If you remove
one, Quickly shows the code for you to add instead.
