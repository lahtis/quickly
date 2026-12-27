#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Record new revisions of the bundled templates for 'quickly upgrade'.

Increase template_version in the template's quickly.json first.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quickly.errors import QuicklyError  # noqa: E402
from quickly.template_history import bundled_templates, record  # noqa: E402

try:
    for template in bundled_templates():
        print(f"{template}: {'recorded' if record(template) else 'already recorded'}")
except QuicklyError as error:
    sys.exit(f"error: {error}")
