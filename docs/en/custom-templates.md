# Custom templates

Quickly automatically discovers user templates in
`~/.config/quickly/templates/` and their snippets in
`~/.config/quickly/snippets/`. If `XDG_CONFIG_HOME` is set to an absolute
path, Quickly uses `$XDG_CONFIG_HOME/quickly/` instead. No environment
setting is needed for this location.

The directory is named `templates` (with an `l`). The misspelling
`tempates` is not recognized. Put each template in its own named directory,
for example `~/.config/quickly/templates/my-template/quickly.json`.

Quickly also discovers bundled templates and collections listed in
`QUICKLY_TEMPLATE_PATH`. Each entry must be an existing absolute directory
containing `templates/` and optionally `snippets/`. Separate multiple entries
with the platform path separator (`:` on Linux). Keep external paths available
when working in projects created from those templates. Only use template
collections you trust.

The repository includes a working [example collection](../../examples/custom-templates).
To install the example in the default user directory from the repository root,
copy its directories into `~/.config/quickly/` (or the corresponding XDG path).
For the default location, run

```bash
mkdir -p ~/.config/quickly/templates ~/.config/quickly/snippets
cp -R examples/custom-templates/templates/console-example ~/.config/quickly/templates/
cp -R examples/custom-templates/snippets/console-example ~/.config/quickly/snippets/
quickly new console-example my-app
```

If `XDG_CONFIG_HOME` is set to an absolute path, replace `~/.config` in
these commands with that directory.

For a temporary example without copying, try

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

An optional `_quickly_defaults` object in that file sets the texts Quickly uses when
the user gives none. It is not copied into projects:

```json
"_quickly_defaults": {
  "description": "$title is a command-line program.",
  "summary": "$title command-line program",
  "next_steps": {"quickly run -- --help": "show the commands"}
}
```

`next_steps` maps the commands shown after `quickly new` to short explanations. Set
`"interface": false` when the template has no user interface for `quickly design`.

## Substitutions and snippets

Text files use Python string-template substitutions. Available variables are
`$name`, `$pkg`, `$title`, `$class_name`, `$app_id`, `$author`, `$website`,
`$description`, `$summary` (a short package description) and `$year`. Use `$$` for
a literal dollar sign. Unknown substitutions are left unchanged. Paths use
`{{pkg}}` and the same variable names in double braces. Binary files are
copied unchanged.

Values are escaped for the file type. Put them inside quoted strings in `.py`,
`.json`, and `.toml` files, and in text or attribute values in `.ui`, `.xml`, and
`.svg` files. Other text files receive the values as they are.

Each snippet directory is a feature name. Run
`quickly add FEATURE NAME` inside the project. Snippets also receive
`$item`, `$item_name`, `$item_class` and `$item_title` and their path equivalents.
The bundled `ubuntu-application` additionally supports `quickly add about`
without a name. Existing destination files are never overwritten.

An optional `snippet.json` in the snippet directory describes the feature:

```json
{
  "name": "panel",
  "version": 1,
  "description": "Add a side panel.",
  "requires_item": true,
  "usage": ["from .${item} import ${item_class}Panel"],
  "post_notes": ["Open the panel from your window code."]
}
```

`name` must match the directory. `requires_item` tells whether the feature needs a
name. `usage` holds code lines or commands and `post_notes` holds explanations. Both
can use the variables above; Quickly shows them after an addition and in
`quickly add KIND --help`.

The following optional fields connect the feature to existing files:

```json
"requires": ["src/{{pkg}}/app.py"],
"vars": {
  "side": {"default": "left", "description": "left or right", "pattern": "left|right"}
},
"operations": [
  {
    "operation": "insert",
    "file": "src/{{pkg}}/app.py",
    "marker": "quickly:startup",
    "lines": ["self.panel = ${item_class}Panel(self, \"$side\")"],
    "unless": "self.panel ="
  }
],
"wired_notes": ["The panel opens with the application."]
```

- `requires` lists files that must exist before the addition.
- `vars` defines extra variables. The user sets them with `--set side=right`, and a value
  must match the whole `pattern`.
- `operations` inserts `lines` before the comment `# quickly:startup` (or
  `<!-- quickly:startup -->`), with the indentation of the marker. Put the marker in your
  template exactly once. If any operation is impossible, none is done, and Quickly shows
  `usage` instead. `unless` names text that would clash with the lines.
- `wired_notes` replaces `usage` in the output when the operations succeeded.

For project-owned source material that can be emitted under the user's
chosen terms, use the example's paired SPDX and template notice. Quickly
removes that exact notice when rendering. Preserve third-party notices and
ensure you have permission to distribute the material under the intended
terms. No project license is selected by default. See [License selection](licenses.md).

`quickly run` starts `python -m PACKAGE`. Other commands that depend on a
particular project layout or packaging metadata require those files and
settings to be provided by the template.
