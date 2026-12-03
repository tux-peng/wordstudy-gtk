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
