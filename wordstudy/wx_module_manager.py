"""Native wxPython module manager using the existing toolkit-neutral downloaders."""
from __future__ import annotations

import locale
import threading

import wx

from .module_downloader import REGISTRY_URL, fetch_catalog, install_module
from .mysword_downloader import CATEGORIES, fetch_mysword_catalog, install_mysword

TYPE_LABELS = {
    "bbl": "Bible", "cmt": "Commentary", "dct": "Dictionary",
    "bok": "Book / Map", "jor": "Journal",
}
LANGUAGE_NAMES = {
    "en": "English", "es": "Spanish", "fr": "French", "de": "German",
    "pt": "Portuguese", "ru": "Russian", "zh": "Chinese", "ja": "Japanese",
    "ko": "Korean", "it": "Italian", "nl": "Dutch", "pl": "Polish",
    "uk": "Ukrainian", "ar": "Arabic", "iw": "Hebrew", "he": "Hebrew",
    "grc": "Ancient Greek", "el": "Greek", "ro": "Romanian",
    "fi": "Finnish", "hu": "Hungarian", "cs": "Czech",
    "bg": "Bulgarian", "id": "Indonesian", "ta": "Tamil", "hi": "Hindi",
}


def language_label(code):
    parts = code.split(" ", 1)
    name = LANGUAGE_NAMES.get(parts[0].lower(), parts[0])
    return name + (" (" + parts[1] + ")" if len(parts) > 1 else "")


def report_list(parent, columns):
    view = wx.ListCtrl(parent, style=wx.LC_REPORT | wx.LC_HRULES)
    for index, (label, width) in enumerate(columns):
        view.InsertColumn(index, label, width=width)
    return view


def fill_rows(view, rows):
    view.Freeze()
    try:
        view.DeleteAllItems()
        for row in rows:
            index = view.InsertItem(view.GetItemCount(), str(row[0]))
            for column, value in enumerate(row[1:], 1):
                view.SetItem(index, column, str(value))
    finally:
        view.Thaw()


def selected_rows(view, items):
    selected = []
    index = view.GetFirstSelected()
    while index != -1:
        if 0 <= index < len(items):
            selected.append(items[index])
        index = view.GetNextSelected(index)
    return selected


class ModuleManagerDialog(wx.Dialog):
    """One modal manager; only one library/network job can run at a time."""

    def __init__(self, parent, library, *, online=False):
        super().__init__(parent, title="Add/Remove Modules", size=(1000, 650),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.library = library
        self.online = bool(online)
        self.changed = False
        self.busy = False
        self.started = False
        self.closed = False
        self.catalog = []
        self.visible_mybible = []
        self.mysword_catalog = []
        self.visible_mysword = []
        self.language_codes = [""]
        self.installed = []

        root = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(root)
        mode = ("Online — MyBible and MySword downloads enabled."
                if self.online else
                "Offline — local imports and uninstalls only. Enable downloads in Preferences.")
        root.Add(wx.StaticText(self, label=mode), 0, wx.EXPAND | wx.ALL, 10)
        self.tabs = wx.Notebook(self)
        root.Add(self.tabs, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        self._build_installed()
        self._build_mybible()
        self._build_mysword()
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        self.status = wx.StaticText(self, label="Ready")
        bottom.Add(self.status, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.close_button = wx.Button(self, wx.ID_CLOSE, "Close")
        bottom.Add(self.close_button, 0)
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, 10)
        self.close_button.Bind(wx.EVT_BUTTON, self._close)
        self.Bind(wx.EVT_CLOSE, self._close)
        self.SetEscapeId(wx.ID_NONE)
        self.SetMinSize((760, 460))
        self.refresh_installed()
        self._update_controls()

    def _page(self, title):
        page = wx.Panel(self.tabs)
        layout = wx.BoxSizer(wx.VERTICAL)
        page.SetSizer(layout)
        self.tabs.AddPage(page, title)
        return page, layout

    def _build_installed(self):
        self.local_page, layout = self._page("Installed Modules")
        layout.Add(wx.StaticText(self.local_page, label=
                   "Import or remove local modules. Personal notes and bookmarks are retained."),
                   0, wx.EXPAND | wx.ALL, 8)
        self.installed_view = report_list(self.local_page, (
            ("Abbr.", 110), ("Title", 350), ("Type", 130), ("File", 290)))
        layout.Add(self.installed_view, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.import_button = wx.Button(self.local_page, label="Import files…")
        self.uninstall_button = wx.Button(self.local_page, label="Uninstall selected")
        self.local_refresh = wx.Button(self.local_page, label="Refresh installed")
        for button, handler in (
            (self.import_button, self.import_files),
            (self.uninstall_button, self.uninstall_selected),
            (self.local_refresh, self.refresh_installed),
        ):
            buttons.Add(button, 0, wx.RIGHT, 8)
            button.Bind(wx.EVT_BUTTON, handler)
        layout.Add(buttons, 0, wx.ALL, 8)
        self.installed_view.Bind(wx.EVT_LIST_ITEM_SELECTED, self._selection_changed)
        self.installed_view.Bind(wx.EVT_LIST_ITEM_DESELECTED, self._selection_changed)

    def _build_mybible(self):
        self.mybible_page, layout = self._page("MyBible (Recommended)")
        top = wx.BoxSizer(wx.HORIZONTAL)
        self.registry_url = wx.TextCtrl(self.mybible_page, value=REGISTRY_URL)
        self.registry_refresh = wx.Button(self.mybible_page, label="Refresh catalog")
        top.Add(self.registry_url, 1, wx.RIGHT, 8)
        top.Add(self.registry_refresh, 0)
        layout.Add(top, 0, wx.EXPAND | wx.ALL, 8)
        filters = wx.BoxSizer(wx.HORIZONTAL)
        self.mybible_search = wx.SearchCtrl(self.mybible_page)
        self.mybible_search.SetDescriptiveText("Search name or abbreviation")
        self.mybible_kind = wx.Choice(self.mybible_page,
            choices=["All types", "Bible", "Commentary", "Dictionary"])
        self.mybible_kind.SetSelection(0)
        self.mybible_language = wx.Choice(self.mybible_page, choices=["All languages"])
        self.mybible_language.SetSelection(0)
        filters.Add(self.mybible_search, 1, wx.RIGHT, 8)
        filters.Add(self.mybible_kind, 0, wx.RIGHT, 8)
        filters.Add(self.mybible_language, 0)
        layout.Add(filters, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.mybible_view = report_list(self.mybible_page, (
            ("Abbr.", 100), ("Description", 340), ("Language", 115),
            ("Type", 110), ("Updated", 110), ("Size", 80)))
        layout.Add(self.mybible_view, 1, wx.EXPAND | wx.ALL, 8)
        self.mybible_download = wx.Button(self.mybible_page, label="Download selected")
        layout.Add(self.mybible_download, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.registry_refresh.Bind(wx.EVT_BUTTON, self.refresh_mybible)
        self.mybible_download.Bind(wx.EVT_BUTTON, self.download_mybible)
        self.mybible_search.Bind(wx.EVT_TEXT, self.filter_mybible)
        self.mybible_kind.Bind(wx.EVT_CHOICE, self.filter_mybible)
        self.mybible_language.Bind(wx.EVT_CHOICE, self.filter_mybible)
        self.mybible_view.Bind(wx.EVT_LIST_ITEM_SELECTED, self._selection_changed)
        self.mybible_view.Bind(wx.EVT_LIST_ITEM_DESELECTED, self._selection_changed)

    def _build_mysword(self):
        self.mysword_page, layout = self._page("MySword")
        selectors = wx.BoxSizer(wx.HORIZONTAL)
        selectors.Add(wx.StaticText(self.mysword_page, label="Language:"),
                      0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.mysword_language = wx.ComboBox(self.mysword_page,
            choices=["All languages"] + sorted(set(LANGUAGE_NAMES.values())))
        self.mysword_language.SetValue("English")
        selectors.Add(self.mysword_language, 1, wx.RIGHT, 8)
        selectors.Add(wx.StaticText(self.mysword_page, label="Type:"),
                      0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.mysword_categories = ["bibles", "books", "dictionaries", "graphics",
                                   "commentaries", "journals"]
        self.mysword_kind = wx.Choice(self.mysword_page,
            choices=[CATEGORIES[key] for key in self.mysword_categories])
        self.mysword_kind.SetSelection(0)
        selectors.Add(self.mysword_kind, 0, wx.RIGHT, 8)
        self.mysword_browse = wx.Button(self.mysword_page, label="Browse selected")
        selectors.Add(self.mysword_browse, 0)
        layout.Add(selectors, 0, wx.EXPAND | wx.ALL, 8)
        layout.Add(wx.StaticText(self.mysword_page, label=
                   "Choose a language and type, then browse. No automatic MySword requests."),
                   0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.mysword_search = wx.SearchCtrl(self.mysword_page)
        self.mysword_search.SetDescriptiveText("Search loaded modules")
        layout.Add(self.mysword_search, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self.mysword_view = report_list(self.mysword_page, (
            ("Module", 480), ("Language", 160), ("Type", 140)))
        layout.Add(self.mysword_view, 1, wx.EXPAND | wx.ALL, 8)
        self.mysword_download = wx.Button(self.mysword_page, label="Download selected")
        layout.Add(self.mysword_download, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.mysword_language.Bind(wx.EVT_TEXT, self.mysword_selection_changed)
        self.mysword_language.Bind(wx.EVT_COMBOBOX, self.mysword_selection_changed)
        self.mysword_kind.Bind(wx.EVT_CHOICE, self.mysword_selection_changed)
        self.mysword_browse.Bind(wx.EVT_BUTTON, self.refresh_mysword)
        self.mysword_search.Bind(wx.EVT_TEXT, self.filter_mysword)
        self.mysword_download.Bind(wx.EVT_BUTTON, self.download_mysword)
        self.mysword_view.Bind(wx.EVT_LIST_ITEM_SELECTED, self._selection_changed)
        self.mysword_view.Bind(wx.EVT_LIST_ITEM_DESELECTED, self._selection_changed)

    def start(self):
        """Start MyBible automatically only after explicit online permission."""
        if self.started:
            return
        self.started = True
        if self.online:
            self.refresh_mybible()

    def _selection_changed(self, event):
        event.Skip()
        self._update_controls()

    def _update_controls(self):
        local = not self.busy
        remote = self.online and local
        self.local_page.Enable(local)
        self.mybible_page.Enable(remote)
        self.mysword_page.Enable(remote)
        self.uninstall_button.Enable(local and bool(self.installed_view.GetSelectedItemCount()))
        self.mybible_download.Enable(remote and bool(self.mybible_view.GetSelectedItemCount()))
        self.mysword_download.Enable(remote and bool(self.mysword_view.GetSelectedItemCount()))
        self.mysword_browse.Enable(remote and bool(self.mysword_language.GetValue().strip())
                                   and self.mysword_kind.GetSelection() != wx.NOT_FOUND)
        self.close_button.Enable(local)

    def _close(self, event):
        if self.busy:
            if isinstance(event, wx.CloseEvent) and event.CanVeto():
                event.Veto()
            return
        self.closed = True
        if self.IsModal():
            self.EndModal(wx.ID_CLOSE)
        else:
            self.Hide()

    def _status(self, message):
        if not self.closed:
            self.status.SetLabel(message)
            self.Layout()

    def _job(self, message, work, done, *, network=False):
        if self.busy or self.closed or (network and not self.online):
            return
        self.busy = True
        self._update_controls()
        self._status(message)

        def worker():
            try:
                result = work()
            except Exception as exc:
                wx.CallAfter(self._finish, done, None, str(exc))
            else:
                wx.CallAfter(self._finish, done, result, None)

        threading.Thread(target=worker, daemon=True).start()

    def _finish(self, done, result, error):
        if self.closed:
            return
        self.busy = False
        try:
            if error is not None:
                self._status("Error: " + error)
                wx.MessageBox(error, "Module manager", wx.OK | wx.ICON_ERROR, self)
            else:
                done(result)
        finally:
            self._update_controls()

    def refresh_installed(self, _event=None):
        if self.busy:
            return
        if _event is not None:
            self.changed = True
        self.installed = list(self.library.refresh())
        fill_rows(self.installed_view, (
            (m.abbreviation, m.title, TYPE_LABELS.get(m.kind, m.kind), m.path.name)
            for m in self.installed))
        self._status(f"{len(self.installed)} installed module(s)")
        self._update_controls()

    def import_files(self, _event=None):
        if self.busy:
            return
        with wx.FileDialog(self, "Import MySword / MyBible modules",
                wildcard="Modules (*.mybible;*.sqlite3;*.zip;*.gz)|*.mybible;*.sqlite3;*.SQLite3;*.zip;*.gz|All files|*.*",
                style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            paths = dialog.GetPaths()
        self._install_many(paths, self.library.import_file, str, network=False)

    def uninstall_selected(self, _event=None):
        if self.busy:
            return
        selected = selected_rows(self.installed_view, self.installed)
        if not selected:
            return
        summary = "\n".join(f"{m.abbreviation} — {m.path.name}" for m in selected[:12])
        if wx.MessageBox(
            f"Delete {len(selected)} selected module file(s)?\n\n{summary}\n\n"
            "Personal notes and bookmarks are retained.",
            "Confirm Uninstall", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING, self
        ) != wx.YES:
            return
        errors = []
        for module in selected:
            try:
                self.library.uninstall_module(module)
            except Exception as exc:
                errors.append(f"{module.abbreviation}: {exc}")
        self.changed = True
        self.refresh_installed()
        self._report(f"Uninstalled {len(selected) - len(errors)} module(s).", errors)

    def _report(self, message, errors):
        self._status(message + (f" {len(errors)} error(s)." if errors else ""))
        if errors:
            wx.MessageBox("\n".join(errors[:12]), "Module manager",
                          wx.OK | wx.ICON_WARNING, self)

    def _install_many(self, items, installer, label, *, network):
        if not items or self.busy or (network and not self.online):
            return

        def work():
            count, errors = 0, []
            for index, item in enumerate(items, 1):
                wx.CallAfter(self._status, f"Installing {index}/{len(items)}: {label(item)}")
                try:
                    count += len(installer(item))
                except Exception as exc:
                    errors.append(f"{label(item)}: {exc}")
            return count, errors

        def done(result):
            count, errors = result
            # An archive can partially import before reporting an error.
            self.changed = True
            self.refresh_installed()
            self._report(f"Installed {count} module(s).", errors)

        self._job("Installing modules…", work, done, network=network)

    def refresh_mybible(self, _event=None):
        if not self.online or self.busy:
            return
        url = self.registry_url.GetValue().strip()
        self._job("Fetching MyBible registry…", lambda: fetch_catalog(url),
                  self._mybible_ready, network=True)

    def _mybible_ready(self, entries):
        self.catalog = entries
        available = {item.language for item in entries if item.language}
        pinned = [code for code in ("en", "es", "fr", "de", "pt", "ru") if code in available]
        self.language_codes = [""] + pinned + sorted(
            available.difference(pinned), key=lambda code: (language_label(code).casefold(), code))
        self.mybible_language.SetItems(["All languages"] + [
            f"{language_label(code)} [{code}]" for code in self.language_codes[1:]])
        tag = (locale.getlocale()[0] or "").replace("-", "_")
        preferred = [tag.casefold(), tag.split("_")[0].casefold()]
        selected = next((i for pref in preferred if pref for i, code in
                         enumerate(self.language_codes) if code.casefold() == pref), 0)
        self.mybible_language.SetSelection(selected)
        self.filter_mybible()

    def filter_mybible(self, _event=None):
        query = self.mybible_search.GetValue().strip().casefold()
        kind = self.mybible_kind.GetStringSelection()
        index = self.mybible_language.GetSelection()
        language = self.language_codes[index] if 0 <= index < len(self.language_codes) else ""
        self.visible_mybible = [
            item for item in self.catalog
            if (not query or query in (item.abbreviation + " " + item.description).casefold())
            and (kind == "All types" or item.kind == kind)
            and (not language or item.language == language)
        ]
        fill_rows(self.mybible_view, (
            (m.abbreviation, m.description, m.language, m.kind, m.updated, m.size)
            for m in self.visible_mybible))
        self._status(f"{len(self.visible_mybible)} of {len(self.catalog)} MyBible modules")
        self._update_controls()

    def download_mybible(self, _event=None):
        self._install_many(selected_rows(self.mybible_view, self.visible_mybible),
            lambda item: install_module(item, self.library), lambda item: item.abbreviation,
            network=True)

    def mysword_selection_changed(self, _event=None):
        self.mysword_catalog = []
        self.filter_mysword()
        self._status("Click Browse selected to load the chosen MySword language and type.")

    def refresh_mysword(self, _event=None):
        if not self.online or self.busy:
            return
        index = self.mysword_kind.GetSelection()
        language = self.mysword_language.GetValue().strip()
        if index == wx.NOT_FOUND or not language:
            return
        if language.casefold() == "all languages":
            language = "all"
        category = self.mysword_categories[index]
        self.mysword_catalog = []
        self.filter_mysword()
        self._job("Fetching MySword catalog…",
                  lambda: fetch_mysword_catalog(category, language),
                  self._mysword_ready, network=True)

    def _mysword_ready(self, result):
        self.mysword_catalog, errors = result
        self.filter_mysword()
        if errors:
            self._report(f"{len(self.mysword_catalog)} MySword modules found.", errors)

    def filter_mysword(self, _event=None):
        query = self.mysword_search.GetValue().strip().casefold()
        self.visible_mysword = [m for m in self.mysword_catalog if not query or query in m.name.casefold()]
        fill_rows(self.mysword_view, ((m.name, m.language, m.kind) for m in self.visible_mysword))
        self._status(f"{len(self.visible_mysword)} of {len(self.mysword_catalog)} MySword modules")
        self._update_controls()

    def download_mysword(self, _event=None):
        self._install_many(selected_rows(self.mysword_view, self.visible_mysword),
            lambda item: install_mysword(item, self.library), lambda item: item.name,
            network=True)
