"""Build the GTK 3 WordStudy desktop app on Windows under MSYS2 UCRT64."""
from pathlib import Path
import os
import sys

from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH).resolve().parent
prefix = Path(sys.prefix)  # MSYS2 UCRT64 Python installation root
if not (prefix / "bin" / "libgtk-3-0.dll").exists():
    raise SystemExit("Run PyInstaller from MSYS2 UCRT64 with GTK 3 installed")

datas = [(str(root / "packaging" / "org.wordstudy.WordStudyGTK.svg"), "assets")]

# Native GObject introspection metadata and GTK resources are runtime files.
# PyInstaller's gi hooks also discover the required binary dependencies.
resources = (
    ("lib/girepository-1.0", "lib/girepository-1.0"),
    ("lib/gdk-pixbuf-2.0", "lib/gdk-pixbuf-2.0"),
    ("share/glib-2.0/schemas", "share/glib-2.0/schemas"),
    ("share/icons/Adwaita", "share/icons/Adwaita"),
    ("share/themes/Adwaita", "share/themes/Adwaita"),
    ("share/locale/en", "share/locale/en"),
)
for source, destination in resources:
    path = prefix / source
    if path.exists():
        datas.append((str(path), destination))

a = Analysis(
    [str(root / "packaging" / "windows_entry.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "gi.repository.Gtk",
        "gi.repository.Gdk",
        "gi.repository.GdkPixbuf",
        "gi.repository.GLib",
        "gi.repository.Gio",
        "gi.repository.GObject",
        "gi.repository.Pango",
        *collect_submodules("wordstudy"),
    ],
    hookspath=[],
    hooksconfig={
        "gi": {
            "module-versions": {"Gtk": "3.0", "Gdk": "3.0"},
            "icons": ["Adwaita"],
            "themes": ["Adwaita"],
            "languages": ["en"],
        }
    },
    runtime_hooks=[str(root / "packaging" / "windows_runtime_hook.py")],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WordStudyGTK",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False,
    upx=False,
    name="WordStudyGTK",
)
