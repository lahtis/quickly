# Releasing Quickly as a Debian package

This guide covers the tool itself. For packaging an application created with
Quickly, see [Debian packaging](packaging.md).

## Build

On Debian or Ubuntu, install the build dependencies:

```bash
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel dpkg-dev git
```

Set the upstream version in `quickly/_versio.py`, update
`debian/changelog` and the release notes, move completed entries from
`CHANGELOG.md` into a dated version section, and commit the changes. The upstream
part of the Debian version must match the Python version. Then run

```bash
./scripts/build-debian.sh
```

The script builds from the committed Git snapshot. It writes the binary
`.deb`, upstream tarball, Debian source package and build metadata to
`dist/debian/DEBIAN_VERSION/`. It refuses to overwrite an existing output
directory. The packages are unsigned.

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
script does not upload anything. Launchpad PPA publishing for Quickly itself
is a separate future release step.
