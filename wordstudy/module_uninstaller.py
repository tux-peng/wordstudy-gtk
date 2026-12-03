"""GTK module-management tab for safely uninstalling library modules."""
from __future__ import annotations

from gi.repository import Gtk

from .modules import Module, ModuleError


TYPE_LABELS = {
    "bbl": "Bible",
    "cmt": "Commentary",
    "dct": "Dictionary",
    "bok": "Book / Map",
    "jor": "Journal",
}


class InstalledModulesTab(Gtk.Box):
    """Manage locally installed modules, regardless of their download source."""

    def __init__(self, parent_window: Gtk.Window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.parent_window = parent_window
        self.installed: list[Module] = []

        info = Gtk.Label(
            label="Remove installed Bibles, commentaries, dictionaries, books, maps, or journals. "
                  "Personal notes, bookmarks and preferences are kept.",
            xalign=0,
        )
        info.set_line_wrap(True)
        self.pack_start(info, False, False, 0)

        self.store = Gtk.ListStore(str, str, str, str, int)
        self.view = Gtk.TreeView(model=self.store)
        selection = self.view.get_selection()
        selection.set_mode(Gtk.SelectionMode.MULTIPLE)
        selection.connect("changed", self._selection_changed)
        for column_index, title in enumerate(("Abbr.", "Title", "Type", "File")):
            renderer = Gtk.CellRendererText()
            column = Gtk.TreeViewColumn(title, renderer, text=column_index)
            column.set_resizable(True)
            if column_index == 1:
                column.set_expand(True)
            self.view.append_column(column)

        scroll = Gtk.ScrolledWindow()
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.view)
        self.pack_start(scroll, True, True, 0)

        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.pack_start(bottom, False, False, 0)
        self.status = Gtk.Label(label="", xalign=0)
        self.status.set_hexpand(True)
        self.status.set_line_wrap(True)
        bottom.pack_start(self.status, True, True, 0)

        refresh = Gtk.Button.new_with_label("Refresh installed")
        refresh.connect("clicked", self.refresh)
        bottom.pack_start(refresh, False, False, 0)
        self.uninstall_button = Gtk.Button.new_with_label("Uninstall selected")
        self.uninstall_button.set_sensitive(False)
        self.uninstall_button.connect("clicked", self.uninstall_selected)
        bottom.pack_start(self.uninstall_button, False, False, 0)
        self.refresh()

    def _selection_changed(self, selection: Gtk.TreeSelection) -> None:
        _model, selected = selection.get_selected_rows()
        self.uninstall_button.set_sensitive(bool(selected))

    def refresh(self, *_args: object) -> None:
        library = self.parent_window.library
        self.installed = list(library.refresh())
        self.store.clear()
        for index, module in enumerate(self.installed):
            self.store.append((
                module.abbreviation, module.title, TYPE_LABELS.get(module.kind, module.kind),
                module.path.name, index,
            ))
        self.status.set_text(f"{len(self.installed)} installed module(s)")
        self.uninstall_button.set_sensitive(False)

    def uninstall_selected(self, *_args: object) -> None:
        selection = self.view.get_selection()
        model, paths = selection.get_selected_rows()
        selected = [self.installed[model[path][4]] for path in paths]
        if not selected:
            return

        count = len(selected)
        confirm = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text=f"Uninstall {count} selected module(s)?",
        )
        names = [f"{mod.abbreviation} — {mod.path.name}" for mod in selected]
        details = "\n".join(names[:12])
        if count > 12:
            details += f"\n… and {count - 12} more"
        confirm.format_secondary_text(
            details + "\n\nOnly the selected module files will be deleted. "
            "Personal notes, bookmarks and preferences will remain."
        )
        confirm.add_button("Cancel", Gtk.ResponseType.CANCEL)
        confirm.add_button("Uninstall", Gtk.ResponseType.OK)
        confirm.set_default_response(Gtk.ResponseType.CANCEL)
        accepted = confirm.run() == Gtk.ResponseType.OK
        confirm.destroy()
        if not accepted:
            return

        app = self.parent_window
        app._autosave_note()
        previous_book = app.current_book
        removed: list[Module] = []
        errors: list[str] = []
        for module in selected:
            try:
                app.library.uninstall_module(module)
                removed.append(module)
            except ModuleError as exc:
                errors.append(f"{module.abbreviation}: {exc}")

        if removed:
            app._populate_modules()
            app.parallel_scroller.set_visible(
                app.parallel_toggle.get_active() and app.parallel_bible is not None
            )
            if previous_book in removed or app.current_bible is None:
                app._show_bible_reader()
            if app.current_bible:
                app.navigate(app._first_available_ref(app.current_bible))
            else:
                app._show_welcome()
            app._set_status(f"Uninstalled {len(removed)} module(s).")
        self.refresh()
        message = f"Uninstalled {len(removed)} of {count} selected module(s)."
        if errors:
            message += " Errors: " + "; ".join(errors[:3])
        self.status.set_text(message)
        if errors:
            app._message("Some modules could not be uninstalled", "\n".join(errors))
