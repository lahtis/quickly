# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from .window import MainWindow  # noqa: E402


class Application(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="$app_id")

    def do_activate(self):
        window = self.props.active_window
        if window is None:
            window = MainWindow(application=self)
        window.present()


def main():
    return Application().run(sys.argv)
