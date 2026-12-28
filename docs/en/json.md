# JSON output

Pass `--json` before the command or after its arguments to receive one JSON
object on stdout. Without it, output remains intended for a terminal.

```sh
quickly add about --json
quickly --json add window settings
quickly release --dry-run --json
```

For `quickly run`, put application arguments after `--`. Everything after
that separator belongs to the application, including `--json`.

## Result format

Every result includes these fields.

| Field | Type | Meaning |
| --- | --- | --- |
| `status` | string | `ok` for success or `error` for failure |
| `message` | string | Human-readable details, including the error when available |
| `created` | array of strings | Paths created by the command |
| `modified` | array of strings | Existing paths changed by the command |
| `next_steps` | array of strings | Suggested actions or integration instructions |
| `data` | object | Additional command-specific information |

Empty arrays and objects mean no information applies. Paths are absolute.
`new` reports the project directory in `created`. File-adding commands report
the individual files. New fields may be added to `data` or the result object.
Consumers should ignore fields they do not recognize.

For example, an error may look like this.

```json
{"status":"error","message":"no quickly.json found here or in a parent directory. Run this inside a project created with 'quickly new'.","created":[],"modified":[],"next_steps":[],"data":{}}
```

Exit code 0 indicates success. A nonzero code indicates failure and corresponds
to `status: "error"`. Application and editor commands propagate their exit
codes, with signal termination represented as 128 plus the signal number.
An interrupted command returns exit code 130 and a JSON error result with the
message `Interrupted.`. Output from launched applications, editors, and
Cambalache goes to stderr in JSON mode. It is not part of the JSON result.
Error messages may include details reported by external tools (for example
`git`, `msgfmt`, `dpkg-buildpackage`, or `dput`) to make failures actionable.

## Command-specific data

- `--version` and `--about` return `version` and, for `--about`, `developer`.
- `add` returns `snippet`, `template`, `wired`, and `wiring_problem`. `wired` is true when
  the piece was connected to the application, false when `next_steps` tells how to do it, and
  null when there is nothing to connect. A dry run also returns `dry_run`,
  `planned_outputs`, `planned_updates`, `skipped`, and `conflicts`, and leaves `created`
  and `modified` empty. With conflicts, its status is `error`.
- `upgrade` returns `template`, `old_revision`, `new_revision`, `dry_run`, and `changes`.
  Each change has a `path`, an `action` (`update`, `merge`, `add`, `conflict`, `deleted`,
  or `exists`), and a `reason`. `--diff` adds `diff`.
- `i18n update` returns `domain`, `languages`, `statistics`, `warnings`, and `dry_run`.
  `statistics` has the `translated`, `needs_review`, and `untranslated` counts of each
  language. A dry run also returns `planned_outputs` and `planned_updates`.
- `license` returns the selected `license`.
- `save` returns `saved` and `commit`. When there is nothing to commit,
  `saved` is false and `commit` is null.
- `run` and `edit` return `application_exit_code` or `editor_exit_code`.
  `edit` also returns `files`.
- `design` returns `project_file` (possibly null) and `process_id`.
- `release` returns `commit`, `tag`, `version`, and `notes`.
  A dry run returns `planned_outputs` and leaves `created` empty.
- `share` returns the PPA `target`, `distribution`, `version`, `commit`,
  `ppa_url`, `output_directory`, and `upload_state`. States include
  `preview`, `uploaded`, and `failed`. Failed uploads may leave artifacts
  listed in `created`. When multiple series are requested, `series`
  contains per-series objects with `distribution`, `version`,
  `output_directory`, and `upload_state`. A retry reports series uploaded by an
  earlier run as `uploaded`.

The interactive `tutorial` command rejects `--json` without creating a
project. It returns `status: "error"` and the message
`tutorial does not support --json in interactive mode`. Use `quickly new`
for noninteractive creation. The command exits with a nonzero code. A JSON
`release` or `share` command requires `--dry-run` or `--yes` to avoid a
confirmation prompt.
`--help --json` returns the help text in `message`.
