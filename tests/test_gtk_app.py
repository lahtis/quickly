# SPDX-License-Identifier: GPL-3.0-or-later
"""Start a generated application in GTK, in Finnish, through 'quickly run'."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from quickly.commands.i18n import compile_catalogs
from quickly.commands.new import create_project
from quickly.project import load_project
from quickly.snippets_core import add_piece

# CI sets this so that a missing dependency fails the job instead of skipping the test.
REQUIRED = os.environ.get("QUICKLY_REQUIRE_GTK") == "1"
METADATA = {"author": "Matti \"Masa\" O'Neil", "website": "https://example.com/?a=1&b=2",
            "description": "Notes & <lists>"}
CATALOG = """msgid ""
msgstr "Content-Type: text/plain; charset=UTF-8\\n"
msgid "Click me"
msgstr "Paina"
msgid "Button clicked!"
msgstr "Painettu!"
msgid "Settings"
msgstr "Asetukset"
msgid "Project website"
msgstr "Projektin sivusto"
"""
# Python imports sitecustomize at startup, so the application itself runs unchanged.
PROBE = '''
import sys
if sys.orig_argv[1:3] == ["-m", "gtk_demo"]:
    import json, os
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gio, GLib, Gtk

    def labels(widget):
        found = [widget.get_label()] if isinstance(widget, (Gtk.Label, Gtk.Button)) else []
        child = widget.get_first_child()
        while child is not None:
            found += labels(child)
            child = child.get_next_sibling()
        return found

    ACTIONS = json.loads(os.environ["QUICKLY_PROBE_ACTIONS"])

    def menu_labels(window):
        button = window.get_titlebar().get_first_child()
        while not isinstance(button, Gtk.MenuButton):
            button = button.get_first_child() or button.get_next_sibling() or button.get_parent().get_next_sibling()
        model = button.get_menu_model()
        return [model.get_item_attribute_value(number, "label", None).get_string()
                for number in range(model.get_n_items())]

    def probe():
        app = Gio.Application.get_default()
        window = app.get_active_window() if app else None
        if window is None:
            return GLib.SOURCE_CONTINUE
        result = {"main": labels(window.get_child())}
        try:
            from gtk_demo.settings_window import SettingsWindow
            window.on_hello_clicked(None)
            result["clicked"] = window.hello_label.get_label()
            settings = SettingsWindow(transient_for=window)
            result["settings"] = [settings.get_title(), *labels(settings.get_child())]
            result["menu"] = menu_labels(window)
            os.environ["PATH"] = os.environ["QUICKLY_PROBE_PATH"]
            for action in ACTIONS:
                before = set(Gtk.Window.list_toplevels())
                app.activate_action(action, None)
                result[action] = [w.get_title() for w in set(Gtk.Window.list_toplevels()) - before]
            app.activate_action("about", None)
            about = next(w for w in Gtk.Window.list_toplevels() if isinstance(w, Gtk.AboutDialog))
            result["about"] = [about.get_website_label(), about.get_comments(), about.get_website(),
                               *about.get_authors()]
        finally:
            with open(os.environ["QUICKLY_PROBE_RESULT"], "w", encoding="utf-8") as stream:
                json.dump(result, stream)
            app.quit()
        return GLib.SOURCE_REMOVE

    GLib.timeout_add(50, probe)
'''

# Snippets that connect themselves, the menu they produce, and the window each action opens.
WIRED = [("window", "settings"), ("dialog", "rename-item"), ("preferences", None), ("treeview", "fruit"),
         ("help-guide", None)]
MENU = ["Asetukset", "Rename Item…", "_Preferences", "Fruit", "_Help", "_About Gtk Demo", "_Quit"]
OPENS = {"show-settings": ["Asetukset"], "ask-rename-item": ["Rename Item"], "preferences": ["Preferences"],
         "show-fruit-table": ["Fruit"], "help": ["Help"]}

SNIPPETS = [
    ("preferences", None),
    ("open-link", None),
    ("dialog", "rename-item"),
    ("module", "task-list"),
    ("treeview", "fruit"),
    ("help-guide", None),
    ("test", None),
]
SNIPPET_CHECKS = '''
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
Gtk.init()

# preferences: a change is applied, saved, and read back; bad files and write errors are handled.
from gtk_demo import preferences, settings
def dark():
    return Gtk.Settings.get_default().get_property("gtk-application-prefer-dark-theme")
window = preferences.PreferencesWindow()
assert not window.dark_switch.get_active()
window.dark_switch.set_active(True)
assert dark() and settings.load() == {"dark_mode": True}
assert preferences.PreferencesWindow().dark_switch.get_active()
for content in (b"[]", b"{", b"\\xff", b'{"dark_mode": "yes"}'):
    settings.settings_file().write_bytes(content)
    assert settings.load() == {"dark_mode": False}, content
preferences.apply_preferences()
assert not dark()
settings.settings_file().unlink()
settings.settings_file().parent.rmdir()
settings.settings_file().parent.write_text("in the way")
window.dark_switch.set_active(False)
assert window.error_label.get_visible()

# open-link: the platform handler is replaced, so no browser starts.
from unittest import mock
from gi.repository import Gio, GLib
from gtk_demo.links import open_link
with mock.patch.object(Gio.AppInfo, "launch_default_for_uri", return_value=True) as launch:
    assert open_link("https://example.com", parent=window)
    assert launch.call_args.args[0] == "https://example.com" and launch.call_args.args[1] is not None
    assert open_link("mailto:me@example.com")
    launch.side_effect = GLib.Error("no handler")
    assert open_link("https://example.com") is False
    launch.reset_mock()
    for bad in ("file:///etc/passwd", "example.com", ""):
        try:
            open_link(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    launch.assert_not_called()

# dialog: only nonempty text is accepted, once, and both buttons and Escape close it.
from gtk_demo.rename_item_dialog import RenameItemDialog
def closes(action):
    dialog = RenameItemDialog(transient_for=window)
    answers, closed = [], []
    dialog.connect("accepted", lambda _dialog, text: answers.append(text))
    dialog.connect("close-request", lambda _dialog: closed.append(True))
    dialog.present()
    assert dialog.get_title() == "Rename Item" and dialog.get_modal()
    action(dialog)
    assert closed == [True]
    return answers
def accept(dialog):
    dialog.entry.set_text("   ")
    assert not dialog.accept_button.get_sensitive()
    dialog.entry.set_text(" New name ")
    assert dialog.accept_button.get_sensitive() and dialog.get_default_widget() is dialog.accept_button
    dialog.accept_button.emit("clicked")
assert closes(accept) == ["New name"]
assert closes(lambda dialog: dialog.cancel_button.emit("clicked")) == []
assert closes(lambda dialog: dialog.on_escape()) == []

# treeview: rows are sorted by the chosen column, searched, and removed.
from gtk_demo.fruit_table import FruitTableWindow
table = FruitTableWindow()
def names():
    return [table.selection.get_item(number).name for number in range(table.selection.get_n_items())]
assert names() == ["Apples", "Oranges", "Pears"]
table.add_row("bananas", 7)
assert names() == ["Apples", "bananas", "Oranges", "Pears"]
table.table.sort_by_column(table.table.get_columns().get_item(1), Gtk.SortType.DESCENDING)
assert names() == ["Pears", "bananas", "Apples", "Oranges"]
table.search.set_text(" AN ")
table.search.emit("search-changed")
assert names() == ["bananas", "Oranges"]
table.selection.set_selected(0)
table.remove_button.emit("clicked")
assert names() == ["Oranges"] and table.rows.get_n_items() == 3
table.search.set_text("nothing")
table.search.emit("search-changed")
assert names() == [] and not table.remove_button.get_sensitive()

# help-guide: Yelp gets the pages in the user's language, and a missing Yelp is explained.
import os, time
from pathlib import Path
from gtk_demo import help_guide
assert help_guide.help_pages() == help_guide.HELP_DIR / "C"
(help_guide.HELP_DIR / "fi").mkdir()
(help_guide.HELP_DIR / "fi/index.page").write_text("<page/>")
assert help_guide.help_pages() == help_guide.HELP_DIR / "fi"
tools = Path.cwd() / "tools"
tools.mkdir()
os.environ["PATH"] = str(tools)
before = len(Gtk.Window.list_toplevels())
assert not help_guide.open_help(window) and len(Gtk.Window.list_toplevels()) == before + 1
(tools / "yelp").write_text(f'#!/bin/sh\\necho "$1" > {tools}/part; /bin/mv {tools}/part {tools}/opened\\n')
(tools / "yelp").chmod(0o755)
assert help_guide.open_help()
deadline = time.monotonic() + 10
while not (tools / "opened").exists() and time.monotonic() < deadline:
    time.sleep(0.02)
assert (tools / "opened").read_text() == f"{help_guide.HELP_DIR / 'fi'}\\n"

print("done")
'''


def finnish_locale():
    """Return an installed UTF-8 locale; gettext ignores LANGUAGE in the C locale."""
    names = subprocess.run(["locale", "-a"], capture_output=True, text=True, check=False).stdout.split()
    usable = [name for name in names if name.lower().endswith((".utf8", ".utf-8")) and not name.startswith("C.")]
    return next((name for name in usable if name.startswith("fi_FI")), usable[0] if usable else None)


def missing_requirement():
    for tool in ("Xvfb", "msgfmt", "locale"):
        if not shutil.which(tool):
            return f"{tool} is not installed"
    check = "import gi; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk"
    if subprocess.run([sys.executable, "-c", check], capture_output=True, check=False).returncode:
        return "PyGObject with GTK 4 is not installed"
    return None if finnish_locale() else "no UTF-8 locale is installed"


class GtkApplicationTest(unittest.TestCase):
    def setUp(self):
        missing = missing_requirement()
        if missing:
            (self.fail if REQUIRED else self.skipTest)(missing)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def start_display(self):
        """Start a private X server and return its display name."""
        server = subprocess.Popen(["Xvfb", "-displayfd", "1", "-screen", "0", "800x600x24", "-nolisten", "tcp"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait)
        self.addCleanup(server.terminate)
        number = server.stdout.readline().strip()
        self.assertTrue(number, "Xvfb did not start")
        return f":{number}"

    def environment(self, *python_path):
        return dict(
            os.environ, DISPLAY=self.start_display(), GDK_BACKEND="x11", GSK_RENDERER="cairo", GTK_A11Y="none",
            DBUS_SESSION_BUS_ADDRESS="disabled:", LC_ALL=finnish_locale(), LANGUAGE="fi",
            XDG_CONFIG_HOME=str(self.tmp / "config"), PYTHONPATH=os.pathsep.join(map(str, python_path)),
        )

    def test_added_snippets_work(self):
        root = create_project("ubuntu-application", "gtk-demo", self.tmp, use_git=False)
        project = load_project(root)
        for kind, item in SNIPPETS:
            add_piece(root, project, kind, item)
        process = subprocess.run([sys.executable, "-c", SNIPPET_CHECKS], cwd=root, env=self.environment(root / "src"),
                                 capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((process.returncode, process.stdout), (0, "done\n"), process.stderr)
        # The generated test imports every added module.
        process = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root,
                                 env=self.environment(), capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertNotIn("skipped", process.stderr)

    def test_application_runs_translated(self):
        root = create_project("ubuntu-application", "gtk-demo", self.tmp, use_git=False, **METADATA)
        project = load_project(root)
        for kind, item in WIRED:
            add_piece(root, project, kind, item)
        (root / "po" / "fi.po").write_text(CATALOG, encoding="utf-8")
        compile_catalogs(root, project, language="fi")
        probe = self.tmp / "probe"
        probe.mkdir()
        (probe / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
        result = self.tmp / "result.json"
        env = dict(self.environment(probe, Path(__file__).resolve().parents[1]), QUICKLY_PROBE_RESULT=str(result),
                   QUICKLY_PROBE_PATH=str(self.tmp),  # Without Yelp, so the help shows a message.
                   QUICKLY_PROBE_ACTIONS=json.dumps(list(OPENS)))
        process = subprocess.run([sys.executable, "-m", "quickly", "run"], cwd=root, env=env,
                                 capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertTrue(result.is_file(), process.stderr)
        shown = json.loads(result.read_text(encoding="utf-8"))
        self.assertIn("Paina", shown["main"], process.stderr)
        self.assertEqual(shown.get("clicked"), "Painettu!", process.stderr)
        self.assertEqual(shown["menu"], MENU, process.stderr)
        self.assertEqual({action: shown.get(action) for action in OPENS}, OPENS, process.stderr)
        for problem in ("Traceback", "CRITICAL"):
            self.assertNotIn(problem, process.stderr)
        self.assertEqual(shown.get("settings", [])[:2], ["Asetukset", "Asetukset"], process.stderr)
        self.assertEqual(shown.get("about"), ["Projektin sivusto", METADATA["description"], METADATA["website"],
                                              METADATA["author"]], process.stderr)


if __name__ == "__main__":
    unittest.main()
