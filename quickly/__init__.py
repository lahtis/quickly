# SPDX-License-Identifier: GPL-3.0-or-later
"""Quickly: create GTK 4 Python apps quickly from templates."""

try:
    from ._versio import __developer__, __version__
except ImportError:
    __version__ = "0.1.0"
    __developer__ = ""
