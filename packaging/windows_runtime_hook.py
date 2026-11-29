"""Configure bundled GTK resource lookup before loading gi on Windows."""
import os
import sys
from pathlib import Path

if sys.platform == "win32" and getattr(sys, "frozen", False):
    base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    typelib = base / "lib" / "girepository-1.0"
    if typelib.is_dir():
        os.environ["GI_TYPELIB_PATH"] = str(typelib)
    share = base / "share"
    if share.is_dir():
        # GTK theme, icon and GLib resource discovery in the portable bundle.
        os.environ["XDG_DATA_DIRS"] = str(share)
    schema = share / "glib-2.0" / "schemas"
    if schema.is_dir():
        os.environ["GSETTINGS_SCHEMA_DIR"] = str(schema)
    pixbuf = base / "lib" / "gdk-pixbuf-2.0" / "2.10.0"
    loaders = pixbuf / "loaders"
    if loaders.is_dir():
        os.environ["GDK_PIXBUF_MODULEDIR"] = str(loaders)
    # Prefer the bundled DLLs to the user's own MSYS2 or system libraries.
    _dll_directory_handles = []
    for folder in (base, base / "bin"):
        if folder.is_dir():
            _dll_directory_handles.append(os.add_dll_directory(str(folder)))
