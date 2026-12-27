# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Load and save the user's settings as JSON."""

import json
import os
from pathlib import Path

# Every setting needs a default. Saved values of another type are ignored.
DEFAULTS = {"dark_mode": False}


def settings_file():
    """Return the settings path, following the XDG base directory rules."""
    base = os.environ.get("XDG_CONFIG_HOME", "")
    directory = Path(base) if os.path.isabs(base) else Path.home() / ".config"
    return directory / "$name" / "settings.json"


def load():
    """Return all settings, using defaults for missing or unusable values."""
    try:
        saved = json.loads(settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    return {key: saved[key] if type(saved.get(key)) is type(default) else default
            for key, default in DEFAULTS.items()}


def save(values):
    """Replace the settings file in one step, so a crash cannot leave half of it."""
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
