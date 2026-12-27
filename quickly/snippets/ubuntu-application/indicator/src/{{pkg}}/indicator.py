# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
"""Show an icon with a menu in the desktop's panel.

The icon uses the StatusNotifierItem D-Bus interface, which KDE, Ubuntu, and many other
desktops support. Without that support nothing is shown and the application works as usual.
"""

import logging
from gettext import gettext as _

from gi.repository import Gio, GLib

ICON = "$icon"
ITEM_PATH = "/StatusNotifierItem"
MENU_PATH = "/StatusNotifierItem/Menu"
WATCHER = "org.kde.StatusNotifierWatcher"

ITEM_XML = """<node><interface name="org.kde.StatusNotifierItem">
  <property name="Category" type="s" access="read"/>
  <property name="Id" type="s" access="read"/>
  <property name="Title" type="s" access="read"/>
  <property name="Status" type="s" access="read"/>
  <property name="IconName" type="s" access="read"/>
  <property name="ItemIsMenu" type="b" access="read"/>
  <property name="Menu" type="o" access="read"/>
  <method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
  <method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
</interface></node>"""

MENU_XML = """<node><interface name="com.canonical.dbusmenu">
  <property name="Version" type="u" access="read"/>
  <property name="TextDirection" type="s" access="read"/>
  <property name="Status" type="s" access="read"/>
  <property name="IconThemePath" type="as" access="read"/>
  <method name="GetLayout">
    <arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
    <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/>
  </method>
  <method name="GetGroupProperties">
    <arg type="ai" direction="in"/><arg type="as" direction="in"/><arg type="a(ia{sv})" direction="out"/>
  </method>
  <method name="GetProperty">
    <arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/>
  </method>
  <method name="Event">
    <arg type="i" direction="in"/><arg type="s" direction="in"/>
    <arg type="v" direction="in"/><arg type="u" direction="in"/>
  </method>
  <method name="EventGroup">
    <arg type="a(isvu)" direction="in"/><arg type="ai" direction="out"/>
  </method>
  <method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
  <method name="AboutToShowGroup">
    <arg type="ai" direction="in"/><arg type="ai" direction="out"/><arg type="ai" direction="out"/>
  </method>
  <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
</interface></node>"""

logger = logging.getLogger(__name__)


class Indicator:
    """The panel icon. While it is visible, the application keeps running without a window."""

    def __init__(self, application):
        self.application = application
        self.visible = False
        # Add your own menu items here: a label and the function to call.
        self.items = [
            (_("Show"), application.activate),
            (_("Quit"), application.quit),
        ]
        self.item_properties = {
            "Category": GLib.Variant("s", "ApplicationStatus"),
            "Id": GLib.Variant("s", "$name"),
            "Title": GLib.Variant("s", "$title"),
            "Status": GLib.Variant("s", "Active"),
            "IconName": GLib.Variant("s", ICON),
            "ItemIsMenu": GLib.Variant("b", False),
            "Menu": GLib.Variant("o", MENU_PATH),
        }
        self.menu_properties = {
            "Version": GLib.Variant("u", 3),
            "TextDirection": GLib.Variant("s", "ltr"),
            "Status": GLib.Variant("s", "normal"),
            "IconThemePath": GLib.Variant("as", []),
        }
        self.connection = application.get_dbus_connection()
        if self.connection is None:
            return
        self.export(ITEM_PATH, ITEM_XML, self.on_item_call, self.item_properties)
        self.export(MENU_PATH, MENU_XML, self.on_menu_call, self.menu_properties)
        Gio.bus_watch_name_on_connection(
            self.connection, WATCHER, Gio.BusNameWatcherFlags.NONE, self.on_panel_appeared, self.on_panel_vanished)

    def export(self, path, xml, on_call, properties):
        interface = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
        self.connection.register_object(
            path, interface, on_call, lambda _connection, _sender, _path, _interface, name: properties[name], None)

    def on_panel_appeared(self, connection, _name, _owner):
        connection.call(WATCHER, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem",
                        GLib.Variant("(s)", (ITEM_PATH,)), None, Gio.DBusCallFlags.NONE, -1, None, self.on_registered)

    def on_registered(self, connection, result):
        try:
            connection.call_finish(result)
        except GLib.Error as error:
            logger.warning("Cannot show the panel icon: %s", error.message)
            return
        if not self.visible:
            self.visible = True
            self.application.hold()

    def on_panel_vanished(self, _connection, _name):
        if self.visible:
            self.visible = False
            if not self.application.get_windows():
                self.application.activate()  # Without the icon, the user could not reach the application.
            self.application.release()

    def on_item_call(self, _connection, _sender, _path, _interface, _method, _parameters, invocation):
        self.application.activate()
        invocation.return_value(None)

    def entry(self, number):
        """Return the properties of a menu entry. Entry 0 is the menu itself."""
        if number == 0:
            return {"children-display": GLib.Variant("s", "submenu")}
        if 0 < number <= len(self.items):
            return {"label": GLib.Variant("s", self.items[number - 1][0])}
        return None

    def on_menu_call(self, _connection, _sender, _path, _interface, method, parameters, invocation):
        values = parameters.unpack()
        numbers = range(1, len(self.items) + 1)
        clicked = []
        if method == "GetLayout":
            parent, depth, _names = values
            children = [GLib.Variant("(ia{sv}av)", (number, self.entry(number), []))
                        for number in numbers] if parent == 0 and depth != 0 else []
            result = GLib.Variant("(u(ia{sv}av))", (1, (parent, self.entry(parent) or {}, children)))
        elif method == "GetGroupProperties":
            wanted = [number for number in values[0] or [0, *numbers] if self.entry(number) is not None]
            result = GLib.Variant("(a(ia{sv}))", ([(number, self.entry(number)) for number in wanted],))
        elif method == "GetProperty":
            value = (self.entry(values[0]) or {}).get(values[1])
            if value is None:
                invocation.return_dbus_error("org.freedesktop.DBus.Error.InvalidArgs", "no such property")
                return
            result = GLib.Variant("(v)", (value,))
        elif method == "Event":
            clicked, result = [values], None
        elif method == "EventGroup":
            clicked, result = values[0], GLib.Variant("(ai)", ([],))
        elif method == "AboutToShow":
            result = GLib.Variant("(b)", (False,))
        else:  # AboutToShowGroup
            result = GLib.Variant("(aiai)", ([], []))
        invocation.return_value(result)
        for number, event, _data, _time in clicked:
            if event == "clicked" and number in numbers:
                self.items[number - 1][1]()
