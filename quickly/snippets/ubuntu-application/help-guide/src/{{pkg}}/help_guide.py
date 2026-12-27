# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Open the help pages of the application. The pages are in help/LANGUAGE/."""

import logging
from gettext import gettext as _
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

HELP_DIR = Path(__file__).parent / "help"

logger = logging.getLogger(__name__)


def help_pages():
    """Return the pages in the user's language, or the original ones in help/C."""
    for language in GLib.get_language_names():
        if (HELP_DIR / language / "index.page").is_file():
            return HELP_DIR / language
    return HELP_DIR / "C"


def open_help(parent=None):
    """Open the pages in Yelp, the GNOME help viewer. Return whether it was started."""
    try:
        Gio.Subprocess.new(["yelp", str(help_pages())], Gio.SubprocessFlags.NONE)
    except GLib.Error as error:
        logger.warning("Cannot open the help: %s", error.message)
        message = Gtk.Window(title=_("Help"), transient_for=parent, modal=True, resizable=False)
        message.set_child(Gtk.Label(
            label=_("The help viewer is not installed. Install the package “yelp” to read the help."),
            wrap=True, max_width_chars=40, margin_top=24, margin_bottom=24, margin_start=24, margin_end=24))
        message.present()
        return False
    return True
