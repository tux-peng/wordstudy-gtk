# WordStudy GTK

Native GTK 3 Bible study application for Linux. Reads unencrypted MySword (`.mybible`) and MyBible (`.SQLite3`) modules.

## Features

- Bible reading, book/chapter navigation, parallel translations with optional verse-by-verse synchronized scrolling, and search
- Commentaries, dictionaries, Strong's references, study books, maps, notes, and bookmarks
- Resizable reading panes, map zoom, and configurable fonts, Strong's, and morphology
- Local module import (`.mybible`, `.SQLite3`, `.zip`, `.gz`) and online module downloaders

## Install

GTK 3 and PyGObject must be provided by your Linux distribution. On Artix/Arch:

```sh
sudo pacman -S python python-gobject gtk3 python-pipx
git clone https://github.com/tux-peng/wordstudy-gtk.git
cd wordstudy-gtk
bash install.sh pipx
```

Use `bash install.sh pip` instead for a private pip virtual environment. The installer checks GTK dependencies, installs the application, and adds a desktop launcher with the SVG icon. It also accepts `--no-desktop` as the second argument.

Launch using `wordstudy-gtk`. For development from the checkout, run `./run.sh`.

Other distributions: install Python 3, GTK 3, GObject introspection, and Python GObject bindings using your package manager before running `install.sh`.

## Experimental wxPython frontend

Development branch: `feature/wxpython-migration`. The existing GTK application
remains the default and is **not** removed. Both interfaces share the same
SQLite modules, Bible/markup parsers, saved notes, bookmarks, and preferences.

wxPython uses the [wxWindows Library Licence](https://www.wxpython.org/pages/license/)
(LGPL-style with a linking exception). That does **not** require changing the
WordStudy application code's Blue Oak Model License; wxPython/wxWidgets and
other bundled dependencies retain their own licences and notices. On Linux,
wxPython normally uses wxGTK (GTK under wxWidgets, **not PyGObject**).

The preview currently offers: book/chapter/reference navigation, Bible and
parallel translation selection, optional **verse-aligned** scrolling, formatted
red-letter and Strong's text, commentary and dictionary lookups, study books,
image/map previews with fit/100%/zoom, local module import/uninstall and online module downloads, Bible or
library search, and shared notes/bookmarks. The main center pane has separate
**Bible** and **Books / Maps** tabs. Cascading Book, Chapter and Verse dropdowns
sit above the full-width Bible reader and list only references present in the
selected translation. Selecting a verse jumps to it and updates notes and
commentary. The toolbar's Zoom − / Zoom + buttons adjust Bible (including
parallel), commentary, dictionary, book and note text in one-point steps for
the current session, without modifying saved font preferences. Preferences
is aligned to the right. The book/chapter/verse dropdowns replace the former
reference entry and previous/next chapter buttons.
**Books / Maps** uses the full
central pane for its own table of contents and wide article reader with **inline, module-local map images** (and an optional full-size image viewer). Commentary,
Dictionary, Notes and Search remain in the right-hand study notebook, with the
dictionary lookup field below its module selector.\nThe preview's unused second Bible reader stays hidden until parallel mode is enabled. Strong's numbers and morphology codes in the Bible reader are clickable and open the Dictionary tab with the code ready for lookup; either kind of tag can be hidden independently in Display Preferences. Display Preferences supports separate reader fonts and sizes, Default/Solarized Light/Solarized Dark palettes, and custom background/text colours (currently applied by the wxPython frontend).

Open **Preferences → Add/Remove Modules** to access the module manager. It contains Installed Modules (including local Import and Uninstall), MyBible (Recommended), and MySword tabs. On first opening it, choose Go online or Stay offline; the choice is remembered and can be changed with **Enable online module downloads** in Preferences. Opening Add/Remove Modules applies any pending online checkbox change immediately; module imports/uninstalls and the online choice are not undone by cancelling Preferences. Offline mode makes no catalog or download requests. Online mode automatically loads the MyBible registry; MySword only browses after you select a language and type and press Browse selected. Existing registry-hidden module filtering remains in effect.

**Not yet migrated:** full rich-text hyperlink activation and a wx-native Windows PyInstaller build. The existing
Windows workflow still builds the GTK version. The wxPython preview includes a
Preferences dialog for separate Bible, study, notes, and title fonts/sizes; these
settings share `preferences.json` with the GTK frontend.

On Artix/Arch (using the distro's Python and wxPython):

```sh
sudo pacman -S python-wxpython wxwidgets-gtk3
python -m wordstudy.wx_main
```

After installing the project using `bash install.sh pipx`, the preview command
is `wordstudy-wx`; the pipx environment uses `--system-site-packages` to see
the distro-provided wxPython. For Windows/macOS development with available
wxPython wheels, use `python -m pip install '.[wx]'`, then
`python -m wordstudy.wx_main`.

## Windows portable build (PyInstaller)

The Windows ZIP is built **natively on Windows** using MSYS2 UCRT64, GTK 3,
PyGObject and PyInstaller. The Linux `install.sh` does not create Windows
executables.

For automated builds, open **Actions → Windows PyInstaller bundle → Run
workflow**, select `feature/windows-pyinstaller`, and download the
`WordStudyGTK-Windows-x64` artifact when the workflow succeeds.
Extract the complete ZIP and run `WordStudyGTK.exe`; keep its `_internal`
folder next to the executable. This is a portable, unsigned build, not an
MSI or Microsoft Store installer.

To build locally, open the **MSYS2 UCRT64** shell on Windows, then:

```sh
pacman -S --needed mingw-w64-ucrt-x86_64-python \
  mingw-w64-ucrt-x86_64-python-gobject \
  mingw-w64-ucrt-x86_64-gtk3 \
  mingw-w64-ucrt-x86_64-gdk-pixbuf2 \
  mingw-w64-ucrt-x86_64-pyinstaller
bash packaging/build-windows.sh
```

The output is `dist/WordStudyGTK/`. Windows Bible modules and notes are
stored under `%LOCALAPPDATA%\\WordStudyGTK` and are not written into the
frozen application directory.

## Modules

Use **Download Modules** to browse MyBible (**Recommended**) or MySword. The **Installed / Uninstall** tab lists locally installed modules from either source; select one or more modules and confirm **Uninstall** to delete their module files. Personal notes, bookmarks and preferences are not removed. MySword loads its website only after a language, module type, and **Browse selected** are chosen. The MyBible catalog excludes entries marked `"hid": true` by default. For developer testing only, launch with `WORDSTUDY_SHOW_HIDDEN_MODULES=1 wordstudy-gtk`; this setting is not exposed in the GUI.

You can also import compatible modules you already have. Download links may depend on third-party service availability; check each module's license before using it.

User modules and notes are stored under `~/.local/share/wordstudy-gtk/` by default.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## License

[Blue Oak Model License 1.0.0](LICENSE). Third-party Bible and study modules have their own licenses.
