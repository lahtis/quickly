# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
import signal
import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from .i18n import setup as setup_i18n  # noqa: E402
from .window import MainWindow  # noqa: E402
# quickly:imports

_ = setup_i18n()


class Application(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="$app_id")

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.set_accels_for_action("app.quit", ["<Control>q"])

        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", self.on_about)
        self.add_action(about)

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_args: self.quit())
        self.add_action(quit_action)
        # quickly:startup

    def do_activate(self):
        window = self.props.active_window
        if window is None:
            window = MainWindow(application=self)
        window.present()

    def on_about(self, _action, _param):
        from .about import create_about_dialog

        dialog = create_about_dialog(parent=self.props.active_window)
        dialog.present()


def main():
    application = Application()

    def interrupt():
        application.quit()
        return GLib.SOURCE_REMOVE

    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, interrupt)
    return application.run(sys.argv)
