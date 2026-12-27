# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

UI_FILE = Path(__file__).parent / "ui" / "$item.ui"


class ${item_class}Window(Gtk.Window):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("$item_title")
        self.set_default_size(480, 320)

        # The interface is defined in ui/$item.ui. Objects are looked up by their id.
        builder = Gtk.Builder.new_from_file(str(UI_FILE))
        content = builder.get_object("content")
        if not isinstance(content, Gtk.Widget):
            raise RuntimeError("content object is missing or not a Gtk.Widget in $item.ui")
        self.set_child(content)
