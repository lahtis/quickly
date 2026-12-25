# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Minimal gettext localization setup."""

import gettext
import locale
from pathlib import Path

DOMAIN = "$pkg"


def _candidate_dirs():
    # Source layout: project root is two levels above this package (src/<pkg>/).
    project_root = Path(__file__).resolve().parent.parent.parent
    yield project_root / "po" / "locale"
    yield Path("/usr/share/locale")


def setup():
    """Install translations when available and return the gettext function."""
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    for directory in _candidate_dirs():
        if directory.is_dir():
            gettext.bindtextdomain(DOMAIN, str(directory))
            break
    gettext.textdomain(DOMAIN)
    return gettext.gettext
