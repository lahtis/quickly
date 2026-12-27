# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Start the application when the user logs in, if the user wants that."""

import logging
from pathlib import Path

from gi.repository import GLib

# The desktop ignores the entry when the program is not installed (TryExec).
ENTRY = """[Desktop Entry]
Type=Application
Name=$title
Exec=$name
TryExec=$name
"""

logger = logging.getLogger(__name__)


def autostart_file():
    return Path(GLib.get_user_config_dir()) / "autostart" / "$name.desktop"


def is_autostart_enabled():
    """Return whether the entry exists and has not been turned off in the desktop's own settings."""
    entry = GLib.KeyFile()
    try:
        entry.load_from_file(str(autostart_file()), GLib.KeyFileFlags.NONE)
    except GLib.Error:
        return False

    def value(key, default):
        try:
            return entry.get_boolean("Desktop Entry", key)
        except GLib.Error:
            return default

    return value("X-GNOME-Autostart-enabled", True) and not value("Hidden", False)


def set_autostart(enabled):
    """Create or remove the entry. Return whether that worked."""
    path = autostart_file()
    try:
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(ENTRY, encoding="utf-8")
        else:
            path.unlink(missing_ok=True)
    except OSError as error:
        logger.warning("Cannot change %s: %s", path, error)
        return False
    return True
