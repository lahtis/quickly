# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Minimal gettext localization setup."""

import gettext
import locale
import os
from pathlib import Path

DOMAIN = "$pkg"


def _candidate_dirs():
    # Source layout: project root is two levels above this package (src/<pkg>/).
    project_root = Path(__file__).resolve().parent.parent.parent
    yield project_root / "po" / "locale"
    yield Path("/usr/share/locale")


def _active_languages():
    languages = []
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable, "")
        if not value or value in {"C", "POSIX"}:
            continue
        for part in value.replace(":", " ").split():
            normalized = part.split(".")[0].split("@")[0]
            if not normalized:
                continue
            if normalized not in languages:
                languages.append(normalized)
            base = normalized.split("_")[0]
            if base and base not in languages:
                languages.append(base)
        if variable != "LANGUAGE":
            break
    return languages


def _select_locale_dir():
    candidates = [directory for directory in _candidate_dirs() if directory.is_dir()]
    languages = _active_languages()
    for directory in candidates:
        if any((directory / lang / "LC_MESSAGES" / f"{DOMAIN}.mo").is_file() for lang in languages):
            return directory
    for directory in candidates:
        if any(directory.glob(f"*/LC_MESSAGES/{DOMAIN}.mo")):
            return directory
    return candidates[0] if candidates else None


def setup():
    """Install translations when available and return the gettext function."""
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    locale_dir = _select_locale_dir()
    if locale_dir is not None:
        gettext.bindtextdomain(DOMAIN, str(locale_dir))
        # GtkBuilder uses the C library's gettext, which has its own binding.
        locale.bindtextdomain(DOMAIN, str(locale_dir))
    gettext.textdomain(DOMAIN)
    return gettext.gettext
