# Continuous integration

The GitHub Actions workflow in `.github/workflows/ci.yml` runs on pushes,
GitHub pull requests, and manual dispatch. Codeberg remains the primary
repository. The workflow runs when changes reach the GitHub mirror.

The Python job tests the supported Python versions. The Debian job builds
Quickly's Debian package from the committed snapshot and installs it in the
container. It checks project generation and snippets from that installation,
and runs a real (non-simulated) `msgfmt`/`quickly i18n compile` and Git
`quickly save` smoke path. The job also builds a source distribution and wheel
and checks an isolated wheel installation outside the checkout.

The PPA tests use simulated signing and upload tools. CI does not publish to
Launchpad or create releases.

## Run checks locally

From the repository root, install Quickly in a virtual environment and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install . build
python -m unittest discover -s tests -v
python -m build
```

For the Debian integration tests, install `dpkg-dev`, `debhelper`, `make`, Git,
and `gettext` (for `msgfmt`). Tests requiring unavailable tools are skipped and
the verbose test output reports the reason.

To check the wheel, install it in a second virtual environment and run
`quickly new` and `quickly add` from outside the checkout.

## Mirror setup

The maintainer must create and synchronize the GitHub mirror. Confirm that a
Codeberg update reaches GitHub and starts the workflow. Pull requests opened
only on Codeberg do not directly trigger GitHub pull request events. Review
their results after the relevant commits are mirrored or opened on GitHub.
