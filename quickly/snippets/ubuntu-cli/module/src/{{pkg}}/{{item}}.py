# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""$item_title: program logic without printing or argument parsing."""

from dataclasses import dataclass, field


@dataclass
class $item_class:
    """An ordered list of unique, nonempty texts."""

    items: list[str] = field(default_factory=list)

    def add(self, text):
        """Add a text without surrounding spaces and return it."""
        text = text.strip()
        if not text:
            raise ValueError("text must not be empty")
        if text in self.items:
            raise ValueError(f"already added: {text}")
        self.items.append(text)
        return text

    def remove(self, text):
        """Remove a text. Raises ValueError when it is not in the list."""
        self.items.remove(text)
