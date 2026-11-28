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

## Modules

Use **Download Modules** to browse MyBible (**Recommended**) or MySword. MySword loads its website only after a language, module type, and **Browse selected** are chosen. The MyBible catalog excludes entries marked `"hid": true` by default. For developer testing only, launch with `WORDSTUDY_SHOW_HIDDEN_MODULES=1 wordstudy-gtk`; this setting is not exposed in the GUI.

You can also import compatible modules you already have. Download links may depend on third-party service availability; check each module's license before using it.

User modules and notes are stored under `~/.local/share/wordstudy-gtk/` by default.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## License

[Blue Oak Model License 1.0.0](LICENSE). Third-party Bible and study modules have their own licenses.
