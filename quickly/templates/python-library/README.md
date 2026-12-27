<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<!-- Quickly template source. Emitted files use the selected project license, if any. -->
# $title

A Python library created with Quickly. It needs only Python.

## License

<!-- quickly:license:start -->
No project license has been selected. Choose terms for your project before
distributing it.
<!-- quickly:license:end -->

## Use

    from $pkg import make_slug

    make_slug("Hyvää päivää!")  # "hyvaa-paivaa"

Install the library for your own programs with pip, preferably in a virtual
environment:

    python3 -m pip install /path/to/$name

`quickly package` builds a Debian package that makes it available to the system's
Python instead.

## Test

    python3 -m unittest discover -s tests

## Layout

- `src/$pkg/__init__.py` - the version and the public functions
- `src/$pkg/slug.py` - the example function
- `src/$pkg/py.typed` - tells type checkers that the library has type hints
- `tests/test_slug.py` - tests

Lines such as `# quickly:exports` mark where `quickly add` inserts code. If you remove
one, Quickly shows the code for you to add instead.
