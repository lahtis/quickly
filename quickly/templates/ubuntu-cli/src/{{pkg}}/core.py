# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""The program's logic. Printing and argument parsing belong in cli.py."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Counts:
    lines: int
    words: int
    characters: int


def count_text(text):
    """Count lines, words, and characters. A last line without a newline counts too."""
    lines = text.count("\n")
    if text and not text.endswith("\n"):
        lines += 1
    return Counts(lines, len(text.split()), len(text))
