# SPDX-License-Identifier: GPL-3.0-or-later
# Quickly template source. Emitted files use the selected project license, if any.
from gettext import gettext as _, textdomain
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GObject, Gtk  # noqa: E402

UI_FILE = Path(__file__).parent / "ui" / "${item}_table.ui"


class ${item_class}Row(GObject.Object):
    """One row of the table. Add an attribute and a column for each new value."""

    def __init__(self, name, count):
        super().__init__()
        self.name = name
        self.count = count


class ${item_class}TableWindow(Gtk.Window):
    """Show rows in a table that can be sorted by its headers and searched."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title(_("$item_title"))
        self.set_default_size(480, 360)

        builder = Gtk.Builder()
        builder.set_translation_domain(textdomain())
        builder.add_from_file(str(UI_FILE))

        def required(name, kind):
            widget = builder.get_object(name)
            if not isinstance(widget, kind):
                raise RuntimeError(f"{name} object is missing or not a {kind.__name__} in {UI_FILE.name}")
            return widget

        self.set_child(required("content", Gtk.Widget))
        self.search = required("search", Gtk.SearchEntry)
        self.table = required("table", Gtk.ColumnView)
        self.remove_button = required("remove_button", Gtk.Button)

        # The rows go through the search filter and the sorter before they are shown.
        self.rows = Gio.ListStore.new(${item_class}Row)
        self.filter = Gtk.CustomFilter.new(self.matches)
        found = Gtk.FilterListModel.new(self.rows, self.filter)
        self.selection = Gtk.SingleSelection.new(Gtk.SortListModel.new(found, self.table.get_sorter()))
        self.table.set_model(self.selection)

        first = self.add_column(_("Name"), "name", expand=True)
        self.add_column(_("Count"), "count")
        self.table.sort_by_column(first, Gtk.SortType.ASCENDING)

        self.search.connect("search-changed", lambda _entry: self.filter.changed(Gtk.FilterChange.DIFFERENT))
        self.selection.connect("notify::selected-item", self.on_selection_changed)
        self.remove_button.connect("clicked", lambda _button: self.remove_selected())
        self.on_selection_changed()

        for name, count in ((_("Apples"), 5), (_("Pears"), 12), (_("Oranges"), 3)):  # Show your own data here.
            self.add_row(name, count)

    def add_column(self, title, attribute, *, expand=False):
        """Add a sortable column that shows one attribute of the rows."""
        def setup(_factory, cell):
            cell.set_child(Gtk.Label(xalign=0))

        def bind(_factory, cell):
            cell.get_child().set_label(str(getattr(cell.get_item(), attribute)))

        def compare(first, second, *_data):
            first, second = getattr(first, attribute), getattr(second, attribute)
            if isinstance(first, str):
                first, second = first.casefold(), second.casefold()
            return (first > second) - (first < second)

        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", setup)
        factory.connect("bind", bind)
        column = Gtk.ColumnViewColumn.new(title, factory)
        column.set_sorter(Gtk.CustomSorter.new(compare, None))
        column.set_expand(expand)
        self.table.append_column(column)
        return column

    def add_row(self, name, count):
        self.rows.append(${item_class}Row(name, count))

    def remove_selected(self):
        row = self.selection.get_selected_item()
        if row is not None:
            found, position = self.rows.find(row)
            if found:
                self.rows.remove(position)

    def matches(self, row, *_data):
        """Return whether the row fits the search text."""
        return self.search.get_text().strip().casefold() in row.name.casefold()

    def on_selection_changed(self, *_args):
        self.remove_button.set_sensitive(self.selection.get_selected_item() is not None)
