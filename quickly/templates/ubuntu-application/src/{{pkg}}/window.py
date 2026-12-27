# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from gettext import gettext as _
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk  # noqa: E402

from .i18n import DOMAIN

UI_FILE = Path(__file__).parent / "ui" / "main.ui"


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title(_("$title"))
        self.set_default_size(480, 320)

        header = Gtk.HeaderBar()
        menu = Gio.Menu()
        # quickly:menu
        menu.append(_("_About $title"), "app.about")
        menu.append(_("_Quit"), "app.quit")
        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_button.set_menu_model(menu)
        header.pack_end(menu_button)
        self.set_titlebar(header)

        # The interface is defined in ui/main.ui. Objects are looked up by their id.
        builder = Gtk.Builder()
        builder.set_translation_domain(DOMAIN)
        builder.add_from_file(str(UI_FILE))
        content = builder.get_object("content")
        if not isinstance(content, Gtk.Widget):
            raise RuntimeError("content object is missing or not a Gtk.Widget")
        self.set_child(content)

        hello_label = builder.get_object("hello_label")
        hello_button = builder.get_object("hello_button")
        if not isinstance(hello_label, Gtk.Label):
            raise RuntimeError("hello_label object is missing or not a Gtk.Label")
        if not isinstance(hello_button, Gtk.Button):
            raise RuntimeError("hello_button object is missing or not a Gtk.Button")
        self.hello_label = hello_label
        hello_button.connect("clicked", self.on_hello_clicked)

    def on_hello_clicked(self, _button):
        self.hello_label.set_label(_("Button clicked!"))
