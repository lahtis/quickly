# Installation

## Ubuntu and Linux Mint 22 (recommended)

On Ubuntu and the Ubuntu-based Linux Mint 22 editions (Cinnamon, MATE, and Xfce),
install Quickly from the Launchpad PPA. Updates then arrive with other system updates.

```bash
sudo add-apt-repository ppa:lahtis/quickly
sudo apt update
sudo apt install quickly
```

Linux Mint selects the packages of its Ubuntu base version automatically. The PPA has no
packages for Linux Mint 21, which is based on Ubuntu 22.04. Use the Debian package there.

## Debian, LMDE, and Linux Mint 21

Download the `_all.deb` asset from
[Codeberg Releases](https://codeberg.org/lahtis/quickly/releases). There is one package
for all of these systems, so you do not need to choose a file by version:

| System | Based on |
| --- | --- |
| Debian 13, LMDE 7 | Debian 13 (Trixie) |
| Debian 12, LMDE 6 | Debian 12 (Bookworm) |
| Linux Mint 21, 21.1, 21.2, and 21.3 | Ubuntu 22.04 (Jammy) |

Open the file with a double-click, or open a terminal in the download directory and
install it with APT. Replace `<version>` with the version you downloaded.

```bash
sudo apt install ./quickly_<version>-1_all.deb
quickly --version
man quickly
```

A package installed this way is not updated automatically. Download and install the new
package when a new version is released.

APT installs the package's required dependencies. See the
[release notes](release-notes.md) for details. The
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
for this project generator.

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

The `ubuntu-cli` and `python-library` templates need only Python. The
`ubuntu-application` template creates a GTK 4 application. On Ubuntu, its runtime
dependencies are installed with:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0
```

Help pages added with `quickly add help-guide` open in Yelp, from the `yelp` package.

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
It is shown in your language when a translation exists. The page describes the installed
version. To read the page of a source checkout, run `man ./docs/man/quickly.1` or, for
example, `man ./docs/man/fi/man1/quickly.1` from the repository root.
