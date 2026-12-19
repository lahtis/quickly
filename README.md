# Quickly

A small, dependency-free tool that creates GTK 4 Python apps from templates.
A modern rewrite of the idea behind Ubuntu Quickly.

## Install (development)

    pip install -e .

## Use

    quickly new ubuntu-application my-app
    cd my-app
    quickly run        # start the app
    quickly design     # edit the UI in Cambalache
    quickly add window settings   # new window: settings_window.py + ui/settings.ui
    quickly package    # build dist/my-app_0.1.0_all.deb
    sudo apt install ./dist/my-app_0.1.0_all.deb

The generated app needs `python3-gi` and `gir1.2-gtk-4.0` (Ubuntu packages).
`quickly design` needs Cambalache (`flatpak install flathub ar.xjuan.Cambalache`).

## Status

Implemented: `new`, `run`, `design`, `add window`, `package` (.deb).
