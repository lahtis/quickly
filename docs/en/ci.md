# Continuous integration

The GitHub Actions workflow in `.github/workflows/ci.yml` runs on pushes,
GitHub pull requests, and manual dispatch. Codeberg remains the primary
repository. The workflow runs when changes reach the GitHub mirror.

The Python job tests the supported Python versions. It runs `ruff` (Pyflakes
and syntax checks) and `unittest` under `coverage`. The Debian job builds
Quickly's Debian package from the committed snapshot and installs it in the
container. It checks project generation and snippets from that installation,
and runs a real (non-simulated) `quickly i18n update`/`compile` and Git
`quickly save` smoke path. The job also builds a source distribution and wheel
and checks an isolated wheel installation outside the checkout.

It also creates an `ubuntu-cli` program, installs its `.deb` package in the container,
and runs it there without GTK. A `python-library` project is imported after installing
its `.deb` package and again after installing it with pip. The installed Quickly also
upgrades a project from an earlier template revision.

A separate job builds Quickly's package on Ubuntu 22.04, the base of Linux Mint 21, with
its older setuptools, and creates a project with the installed package.

The GTK job starts a generated application on a virtual display in Finnish. It
checks that the main window, every connected snippet, and the About dialog open and show
translated text.

The PPA tests use simulated signing and upload tools. CI does not publish to
Launchpad or create releases.

## Run checks locally

From the repository root, install Quickly in a virtual environment and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install . build ruff coverage
python -m ruff check quickly tests
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
python -m build
```

The canonical test command is:

```bash
python -m unittest discover -s tests -v
```

`pyproject.toml` also contains a minimal pytest configuration for convenience,
but CI and contributor docs use `unittest` as the supported runner.

For the Debian integration tests, install `dpkg-dev`, `debhelper`, `make`, Git,
and `gettext` (for `msgfmt`). Tests requiring unavailable tools are skipped and
the verbose test output reports the reason. The GTK test also needs PyGObject,
GTK 4, Xvfb, `dbus-daemon`, and a UTF-8 locale. Set `QUICKLY_REQUIRE_GTK=1` to make it fail
instead of being skipped when something is missing.

To check the wheel, install it in a second virtual environment and run
`quickly new` and `quickly add` from outside the checkout.

## Mirror setup

The maintainer must create and synchronize the GitHub mirror. Confirm that a
Codeberg update reaches GitHub and starts the workflow. Pull requests opened
only on Codeberg do not directly trigger GitHub pull request events. Review
their results after the relevant commits are mirrored or opened on GitHub.
