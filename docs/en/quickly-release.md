# Releasing Quickly as a Debian package

This guide covers the tool itself. For packaging an application created with
Quickly, see [Debian packaging](packaging.md).

## Build

On Debian or Ubuntu, install the build dependencies:

```bash
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel dpkg-dev git
```

If a bundled template changed, check that `scripts/record_template.py` reports it as
recorded; `quickly upgrade` needs every released content.

Set the upstream version in `quickly/_versio.py`, update
`debian/changelog`, move completed entries from
`CHANGELOG.md` into a dated version section, and commit the changes. The upstream
part of the Debian version must match the Python version. Then run

```bash
./scripts/build-debian.sh
```

The script builds from the committed Git snapshot. It writes the binary
`.deb`, upstream tarball, Debian source package and build metadata to
`dist/debian/DEBIAN_VERSION/`. It refuses to overwrite an existing output
directory. The packages are unsigned.

Write the release text for Codeberg next to the packages, in
`dist/debian/DEBIAN_VERSION/release-notes.md` and `release-notes.fi.md`. Use full web
addresses in its links. Do not keep release texts under `docs/`.

## Verify and publish

Install the binary on a clean Debian or Ubuntu system using
`sudo apt install ./quickly_VERSION_REVISION_all.deb` with the actual filename.
Run `quickly --version`, `man quickly`, and create a sample project with
`quickly new ubuntu-application my-app` followed by `quickly add about` inside
the project. Test optional GTK execution with the distribution's PyGObject
and GTK 4 packages installed.

Review the artifacts and release notes before creating a Codeberg release
for the corresponding commit. Attach the `_all.deb` file and optionally
the source package files. Publishing and signing are manual steps. The build
script does not upload anything.

## Launchpad PPA (maintainer)

`./scripts/publish-ppa.sh` builds signed Debian source packages for one or more
Ubuntu series. It is a maintainer tool; it is not used by the Quickly CLI at
runtime and it is not installed as a user command.

Prerequisites:

- The build dependencies from [Build](#build), plus `devscripts` (`dch`) and
  `dput` for uploads.
- A GPG key registered in Launchpad and a configured PPA.
- `DEBFULLNAME` and `DEBEMAIL` set in the environment or `~/.devscripts`.

The script builds from a committed Git ref (default `HEAD`) and does not modify
the working tree. It writes artifacts to `dist/ppa/<version>/`.

```bash
# Preview
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking --dry-run

# Build signed source packages
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking

# Build and upload
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking --upload
```

Options:

- `--ppa PPA` - Launchpad PPA target (required).
- `--series SERIES` - comma/space-separated Ubuntu codenames (required).
- `--version-suffix SFX` - suffix added before the series suffix (default `ppa1`).
- `--key KEYID` - GPG key ID for `dpkg-buildpackage -k`.
- `--include-orig` / `--no-orig` - include or omit the original source tarball.
- `--orig-file PATH` - reuse an existing orig tarball (use the exact file
  already accepted by Launchpad for the same upstream version).
- `--git-ref REF` - Git ref to build from (default `HEAD`).
- `--upload` - run `dput` for each built `_source.changes`.
- `--dry-run` - print actions without building or uploading.

When uploading the same upstream version to multiple series, upload the
original source tarball only once. The default `auto` mode includes orig for the
first series and omits it for later series in the same run. If a previous upload
already accepted the orig, rebuild remaining series with `--no-orig` and pass
`--orig-file` pointing to the accepted orig tarball. Also use `--git-ref` for
the commit that matches that orig.

After upload, check Launchpad acceptance mail and the PPA packages/builds pages.
Publishing happens only after Launchpad builds and publishes the packages.
