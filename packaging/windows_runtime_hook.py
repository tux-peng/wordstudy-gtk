"""Configure bundled GTK resource lookup before loading gi on Windows."""
import os
import re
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
        # MSYS2's loader cache may contain the build machine's absolute paths.
        # Rewrite it to point at loader DLLs in this portable folder.
        cache = pixbuf / "loaders.cache"
        if cache.is_file():
            data = cache.read_text(encoding="utf-8", errors="replace")
            def local_loader(match):
                path = loaders / match.group(1).replace("\\\\", "/").split("/")[-1]
                return '"' + path.as_posix() + '"' if path.is_file() else match.group(0)
            data = re.sub(r'^"([^"\\n]+[.]dll)"', local_loader, data, flags=re.MULTILINE | re.IGNORECASE)
            cache_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "WordStudyGTK" / "cache"
            try:
                cache_dir.mkdir(parents=True, exist_ok=True)
                local_cache = cache_dir / "gdk-pixbuf-loaders.cache"
                local_cache.write_text(data, encoding="utf-8")
                os.environ["GDK_PIXBUF_MODULE_FILE"] = str(local_cache)
            except OSError:
                pass
    # Prefer the bundled DLLs to the user's own MSYS2 or system libraries.
    _dll_directory_handles = []
    for folder in (base, base / "bin"):
        if folder.is_dir():
            _dll_directory_handles.append(os.add_dll_directory(str(folder)))
