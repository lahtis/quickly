# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from gettext import gettext as _, textdomain
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GObject, Gtk  # noqa: E402

UI_FILE = Path(__file__).parent / "ui" / "${item}_dialog.ui"


class ${item_class}Dialog(Gtk.Window):
    """Ask for one line of text. Emits "accepted" with the text; Escape cancels."""

    __gsignals__ = {"accepted": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title(_("$item_title"))
        self.set_default_size(360, -1)
        self.set_modal(True)

        builder = Gtk.Builder()
        builder.set_translation_domain(textdomain())
        builder.add_from_file(str(UI_FILE))

        def required(name, kind):
            widget = builder.get_object(name)
            if not isinstance(widget, kind):
                raise RuntimeError(f"{name} object is missing or not a {kind.__name__} in {UI_FILE.name}")
            return widget

        self.set_child(required("content", Gtk.Widget))
        self.entry = required("entry", Gtk.Entry)
        self.accept_button = required("accept_button", Gtk.Button)
        self.cancel_button = required("cancel_button", Gtk.Button)

        self.entry.connect("changed", self.on_changed)
        self.accept_button.connect("clicked", self.on_accept)
        self.cancel_button.connect("clicked", lambda _button: self.close())
        self.set_default_widget(self.accept_button)  # Enter in the entry accepts.
        self.on_changed(self.entry)

        shortcuts = Gtk.ShortcutController()
        shortcuts.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"), Gtk.CallbackAction.new(self.on_escape)))
        self.add_controller(shortcuts)

    def on_changed(self, entry):
        self.accept_button.set_sensitive(bool(entry.get_text().strip()))

    def on_accept(self, _button):
        text = self.entry.get_text().strip()
        if text:
            self.emit("accepted", text)
            self.close()

    def on_escape(self, *_args):
        self.close()
        return True
