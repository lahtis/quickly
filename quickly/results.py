# SPDX-License-Identifier: GPL-3.0-or-later
"""Structured command results for the optional JSON interface."""

from dataclasses import dataclass, field


@dataclass
class CommandResult:
    exit_code: int = 0
    message: str = ""
    created: list = field(default_factory=list)
    modified: list = field(default_factory=list)
    next_steps: list = field(default_factory=list)
    data: dict = field(default_factory=dict)

    def as_dict(self):
        return {
            "status": "ok" if self.exit_code == 0 else "error",
            "message": self.message,
            "created": self.created,
            "modified": self.modified,
            "next_steps": self.next_steps,
            "data": self.data,
        }


def json_enabled(args):
    return getattr(args, "json", False)


def complete(args, exit_code=0, **fields):
    """Return structured data in JSON mode and the usual exit code otherwise."""
    return CommandResult(exit_code=exit_code, **fields) if json_enabled(args) else exit_code
