# Localization

Generated `ubuntu-application` projects include a minimal gettext scaffold. It is
dependency-light (Python standard library `gettext` and GTK Builder
translations) and works without compiled catalogs.

## Layout

```text
my-app/
├── po/
│   ├── LINGUAS          # language codes, one per line
│   ├── POTFILES.in      # source files containing translatable strings
│   └── locale/          # compiled catalogs for local runs (optional)
└── src/my_app/
    ├── i18n.py          # gettext setup
    ├── app.py
    ├── window.py
    ├── about.py
    └── ui/
        ├── main.ui
        └── about.ui
```

`POTFILES.in` lists the source files that contain translatable strings.
`LINGUAS` lists available language codes (for example `fi`).

## Translation domain

The translation domain is the package name (`$pkg` in the template, for example
`my_app`). It is the gettext text domain, not the application's display name.

The same domain name is used in:

- `src/<pkg>/i18n.py` (`DOMAIN`)
- the installed catalog path:
  `/usr/share/locale/<lang>/LC_MESSAGES/<domain>.mo`
- the local development catalog path:
  `po/locale/<lang>/LC_MESSAGES/<domain>.mo`
- gettext calls/bindings (`bindtextdomain(DOMAIN, ...)`, `textdomain(DOMAIN)`)

### Changing the domain

Changing the domain later is error-prone. If you need a different domain,
update all of these together:

- `DOMAIN` in `src/<pkg>/i18n.py`
- `.pot`/`.po` file names you generate under `po/`
- compiled `.mo` file names under `po/locale/<lang>/LC_MESSAGES/`
- any packaging/install scripts that copy locale catalogs

Use the package name unless you have a specific reason not to. It is stable and
matches the generated project structure.

## String conventions

- Python: mark user-visible strings with `_()` (from `gettext.gettext`).
- GTK Builder UI: mark user-visible properties with `translatable="yes"`.
- Keep the application name/version/technical identifiers untranslated unless
  they are meant to be shown as natural-language text.

The generated code sets the GtkBuilder translation domain with
`Gtk.Builder.set_translation_domain(DOMAIN)` before loading UI files. This
avoids depending on a `<interface domain="...">` attribute in the `.ui` file
(Cambalache export may omit it).

`i18n.py` binds the domain with both `gettext.bindtextdomain` and
`locale.bindtextdomain`. Python strings use the first binding. GtkBuilder uses
the C library's gettext, which needs the second one to find catalogs in
`po/locale`. Projects created with an older Quickly can add the
`locale.bindtextdomain(DOMAIN, str(locale_dir))` call to their `i18n.py`.

## Translation workflow

Both commands need the gettext tools, for example from the `gettext` package in Ubuntu.
In the examples, `fi` is the language code of Finnish.

### 1. Start a language

```sh
quickly i18n update --lang fi
```

This collects the texts of the files listed in `po/POTFILES.in` into `po/<pkg>.pot`,
creates `po/fi.po`, and adds the language to `po/LINGUAS`.

### 2. Translate the texts

Write the translations into `po/fi.po` with a text editor or a program such as Poedit:

```text
msgid "Button clicked!"
msgstr "Painiketta painettiin!"
```

### 3. Compile and try it

```sh
quickly i18n compile
LANGUAGE=fi quickly run
```

### 4. Update after changing the application

```sh
quickly i18n update
```

This adds new texts to every language and keeps the finished translations. It also shows
how much of each language is translated. When a text has changed a little, its old
translation is kept but marked `fuzzy`. The application does not use it until you check it
and remove the mark. Files whose texts did not change are left alone. `--dry-run` shows
what would change.

`quickly add` lists the files it creates in `po/POTFILES.in`. Add your own source files to
the list by hand. The command warns about files that contain translatable texts but are not
listed. Help pages and the `.desktop` file are not included.

### Use the gettext tools directly

The files are ordinary gettext files, so the standard tools work too:

```sh
xgettext --from-code=UTF-8 --keyword=_ --add-location=file --files-from=po/POTFILES.in -o po/<pkg>.pot
msginit --locale=<lang> --input=po/<pkg>.pot --output-file=po/<lang>.po    # new language
msgmerge --update --add-location=file po/<lang>.po po/<pkg>.pot            # existing language
mkdir -p po/locale/<lang>/LC_MESSAGES
msgfmt po/<lang>.po -o po/locale/<lang>/LC_MESSAGES/<pkg>.mo
```

`quickly run` can use catalogs from `po/locale/...` without installing the
application.

## Runtime lookup

The generated app selects a locale directory in this order:

1. `po/locale` in the project source tree (development)
2. `/usr/share/locale` (installed system location)

It prefers a directory that contains a catalog for the active language, then a
directory that contains any catalog for the domain. If no catalog is found,
gettext falls back to the original English strings.

## Test languages during development

Run the app with a specific language:

```sh
LANGUAGE=fi quickly run
LANGUAGE=en quickly run
```

`LANGUAGE` is useful on a non-English desktop when you want to verify the
English source strings or a specific translation. If a translation is only
partially available, untranslated strings fall back to English (the `msgid`
source text).

## Packaging

`quickly package` and `quickly share` install compiled catalogs found under
`po/locale/**/LC_MESSAGES/*.mo` into:

```text
/usr/share/locale/<lang>/LC_MESSAGES/<domain>.mo
```

Compile `.mo` files before building a package if you want translations included.
