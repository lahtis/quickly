# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Turn text into short names for addresses and files."""

import re
import unicodedata


def make_slug(text: str) -> str:
    """Return the text in lowercase ASCII letters and digits, separated by hyphens.

    Accents are removed. Characters without an ASCII form are left out.
    Raises ValueError when nothing remains.
    """
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii")
    slug = "-".join(re.findall("[a-z0-9]+", ascii_text))
    if not slug:
        raise ValueError(f"no letters or digits to use in {text!r}")
    return slug
