# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

UI_FILE = Path(__file__).parent / "ui" / "main.ui"


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("$title")
        self.set_default_size(480, 320)

        # The interface is defined in ui/main.ui. Objects are looked up by their id.
        builder = Gtk.Builder.new_from_file(str(UI_FILE))
        self.set_child(builder.get_object("content"))

        self.hello_label = builder.get_object("hello_label")
        builder.get_object("hello_button").connect("clicked", self.on_hello_clicked)

    def on_hello_clicked(self, button):
        self.hello_label.set_label("Button clicked!")
