# Installation

## Development install

From the repository root, install Quickly into the active Python environment:

```sh
python3 -m pip install -e .
```

Confirm the command is available:

```sh
quickly --version
quickly --help
```

## Generated application requirements

The `ubuntu-application` template creates a GTK 4 application. On Ubuntu, its
runtime dependencies are installed with:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0
```

The `quickly design` command also requires Cambalache. One installation option
is:

```sh
flatpak install flathub ar.xjuan.Cambalache
```

## Packaging requirements

`quickly package` builds a Debian package and requires `dpkg-deb`, so run it on
Debian or Ubuntu.
