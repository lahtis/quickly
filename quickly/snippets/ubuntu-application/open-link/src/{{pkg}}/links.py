# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Open links in the user's default applications."""

import logging
from urllib.parse import urlsplit

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib  # noqa: E402

# Other schemes, such as file:, could open local files when a link comes from outside.
ALLOWED_SCHEMES = {"http", "https", "mailto"}

logger = logging.getLogger(__name__)


def open_link(uri, parent=None):
    """Open a web or email link. Return whether an application was started."""
    if urlsplit(uri).scheme not in ALLOWED_SCHEMES:
        raise ValueError(f"unsupported link: {uri}")
    context = parent.get_display().get_app_launch_context() if parent is not None else None
    try:
        return Gio.AppInfo.launch_default_for_uri(uri, context)
    except GLib.Error as error:
        logger.warning("Cannot open %s: %s", uri, error.message)
        return False
