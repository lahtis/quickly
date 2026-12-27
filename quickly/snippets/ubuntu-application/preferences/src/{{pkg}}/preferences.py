# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from gettext import gettext as _, textdomain
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from . import settings  # noqa: E402

UI_FILE = Path(__file__).parent / "ui" / "preferences.ui"


def apply_preferences(values=None):
    """Apply the given or saved settings to the running application."""
    values = settings.load() if values is None else values
    gtk_settings = Gtk.Settings.get_default()
    if gtk_settings is not None:
        gtk_settings.set_property("gtk-application-prefer-dark-theme", values["dark_mode"])


class PreferencesWindow(Gtk.Window):
    """Show the settings. Changes are applied and saved at once."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title(_("Preferences"))
        self.set_default_size(400, -1)
        self.set_modal(True)

        builder = Gtk.Builder()
        builder.set_translation_domain(textdomain())
        builder.add_from_file(str(UI_FILE))
        content = builder.get_object("content")
        dark_switch = builder.get_object("dark_switch")
        error_label = builder.get_object("error_label")
        if not isinstance(content, Gtk.Widget):
            raise RuntimeError("content object is missing or not a Gtk.Widget in preferences.ui")
        if not isinstance(dark_switch, Gtk.Switch):
            raise RuntimeError("dark_switch object is missing or not a Gtk.Switch in preferences.ui")
        if not isinstance(error_label, Gtk.Label):
            raise RuntimeError("error_label object is missing or not a Gtk.Label in preferences.ui")
        self.set_child(content)
        self.error_label = error_label

        self.values = settings.load()
        self.dark_switch = dark_switch
        dark_switch.set_active(self.values["dark_mode"])
        dark_switch.connect("notify::active", self.on_dark_mode_changed)

    def on_dark_mode_changed(self, switch, _property):
        self.change("dark_mode", switch.get_active())

    def change(self, key, value):
        """Apply one setting and save it, telling the user when saving fails."""
        self.values[key] = value
        apply_preferences(self.values)
        try:
            settings.save(self.values)
        except OSError as error:
            self.error_label.set_label(_("Could not save the settings: {error}").format(error=error))
            self.error_label.set_visible(True)
        else:
            self.error_label.set_visible(False)
