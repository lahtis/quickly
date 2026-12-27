<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<!-- Quickly template source. Emitted files use the selected project license, if any. -->
# $title

A command-line program created with Quickly. It needs only Python.

## License

<!-- quickly:license:start -->
No project license has been selected. Choose terms for your project before
distributing it.
<!-- quickly:license:end -->

## Run

    quickly run -- count README.md

`quickly run` starts the program in the project directory, so relative file names
are looked up there. To run the program from any directory instead:

    PYTHONPATH=/path/to/$name/src python3 -m $pkg count notes.txt

## Usage

    $name count FILE...          count lines, words, and characters
    $name count < FILE           read standard input
    $name count --json FILE...   write the result as JSON

Files must be UTF-8 text. The exit code is 0 for success, 1 when a file cannot be
read, and 2 for wrong usage.

## Test

    python3 -m unittest discover -s tests

## Layout

- `src/$pkg/cli.py` - commands, options, and messages
- `src/$pkg/core.py` - the logic, without printing or argument parsing
- `tests/test_cli.py` - tests for both

Lines such as `# quickly:commands` mark where `quickly add` inserts code. If you remove
one, Quickly shows the code for you to add instead.
