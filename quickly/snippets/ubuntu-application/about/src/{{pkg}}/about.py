# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from gettext import textdomain
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from . import __version__

UI_FILE = Path(__file__).parent / "ui" / "about.ui"


def create_about_dialog(parent=None):
    """Create an About dialog for the application."""
    builder = Gtk.Builder()
    builder.set_translation_domain(textdomain())
    builder.add_from_file(str(UI_FILE))
    dialog = builder.get_object("about_dialog")
    if not isinstance(dialog, Gtk.AboutDialog):
        raise RuntimeError("about_dialog object is missing or not a GtkAboutDialog")
    dialog.set_version(__version__)
    author = "$author"
    if author:
        dialog.set_authors([author])
        dialog.set_copyright(f"© $year {author}")
    website = "$website"
    if website:
        dialog.set_website(website)
    if parent is not None:
        dialog.set_transient_for(parent)
        dialog.set_modal(True)
    return dialog
