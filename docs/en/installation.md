# Installation

## Install from a Debian package

Download the `_all.deb` asset from
[Codeberg Releases](https://codeberg.org/lahtis/quickly/releases) when
available. Open a terminal in the download directory and install it with APT.
For version 0.1.2, use

```bash
sudo apt install ./quickly_0.1.2-1_all.deb
quickly --version
man quickly
```

APT installs the package's required dependencies. For a newer release, use
the downloaded filename. See the [release notes](release-notes.md) for details.
A Launchpad PPA for Quickly is planned for later. The
[release guide](quickly-release.md) covers building the package locally.

## Install from source

Clone the Codeberg repository and install Quickly into a virtual environment:

```bash
git clone https://codeberg.org/lahtis/quickly.git
cd quickly
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install .
```

The [PyPI project named quickly](https://pypi.org/project/quickly/) is an
unrelated LilyPond tool. Use the Debian package or Codeberg source checkout
for this GTK application generator.

The virtual environment uses system packages so that a distribution-provided
Python can access `gi` when running generated applications. On Debian or Ubuntu,
install `python3-venv` if virtual environment creation is unavailable. Use the
distribution's Python for the environment and see the GTK requirements below.

Confirm the command is available:

```sh
quickly --version
quickly --help
```

## Development install

For an editable installation, activate the environment and run this from the
checkout root instead:

```sh
python -m pip install -e .
```

## Git

`quickly new` uses Git by default. Install Git through your distribution's
package manager or pass `--no-git` to skip initialization. See the
[Git guide](git.md) for details.

## Generated application requirements

The `ubuntu-cli` and `python-library` templates need only Python. The `ubuntu-application` template creates
a GTK 4 application. On Ubuntu, its
runtime dependencies are installed with:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0
```

The `quickly design` command also requires Cambalache. Install it through your
distribution's package manager or with Flatpak:

```sh
flatpak install flathub ar.xjuan.Cambalache
```

## Packaging requirements

`quickly package` builds a Debian package and requires `dpkg-deb`, so run it on
Debian or Ubuntu.

For Launchpad publishing, install the additional tools listed in the
[PPA guide](ppa.md).

## Manual page

After installing Quickly, run `man quickly` to read the command manual.
The source is available in `docs/man/quickly.1` and can be previewed with
`man ./docs/man/quickly.1` from the repository root.
