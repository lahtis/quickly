# Custom templates

Quickly discovers bundled templates and templates in directories explicitly
listed in `QUICKLY_TEMPLATE_PATH`. Each entry must be an existing absolute
directory. Separate multiple entries with the platform path separator
(`:` on Linux). Keep the setting available when working in projects created
from those templates, especially when using `quickly add` or checking template
revisions. Only use template collections you trust.

The repository includes a working [example collection](../../examples/custom-templates).
From the repository root, try

```bash
export QUICKLY_TEMPLATE_PATH="$PWD/examples/custom-templates"
quickly new console-example my-app --no-git
cd my-app
quickly run
quickly add module helpers
```

## Collection layout

```text
collection/
  templates/
    my-template/
      quickly.json
      {{pkg}}/
        __init__.py
        __main__.py
  snippets/
    my-template/
      module/
        {{pkg}}/
          {{item}}.py
```

The `snippets` directory is optional. Template names must start with a
lowercase letter and contain only lowercase letters, digits, hyphens and
underscores. Names must be unique across all configured collections and the
bundled templates. Duplicate names cause an error.

Each project template must include a `quickly.json` with `template` set to
the directory name, a positive integer `template_version`, and `name` and
`pkg` set to `$name` and `$pkg`. Quickly adds the generator and schema
versions when creating the project. Increment the template revision when
changing the template contract. Older projects are never rewritten
automatically. See [Compatibility](compatibility.md).

## Substitutions and snippets

Text files use Python string-template substitutions. Available variables are
`$name`, `$pkg`, `$title`, `$class_name` and `$app_id`. Use `$$` for
a literal dollar sign. Unknown substitutions are left unchanged. Paths use
`{{pkg}}` and the same variable names in double braces. Binary files are
copied unchanged.

Each snippet directory is a feature name. Run
`quickly add FEATURE NAME` inside the project. Snippets also receive
`$item`, `$item_class` and `$item_title` and their path equivalents.
The bundled `ubuntu-application` additionally supports `quickly add about`
without a name. Existing destination files are never overwritten.

For project-owned source material that can be emitted under the user's
chosen terms, use the example's paired SPDX and template notice. Quickly
removes that exact notice when rendering. Preserve third-party notices and
ensure you have permission to distribute the material under the intended
terms. No project license is selected by default. See [License selection](licenses.md).

`quickly run` starts `python -m PACKAGE`. Other commands that depend on a
particular project layout or packaging metadata require those files and
settings to be provided by the template.
