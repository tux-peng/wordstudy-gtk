"""App entry point. `python3 -m wordstudy`"""
import sys


def main():
    if "--check-runtime" in sys.argv:
        # Lightweight frozen-build smoke test; does not require a display.
        try:
            import gi
            gi.require_version("Gtk", "3.0")
            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import Gtk, GdkPixbuf, GLib, Gio, Pango  # noqa: F401
            from .modules import Library
            import tempfile
            from pathlib import Path
            with tempfile.TemporaryDirectory(prefix="wordstudy-smoke-") as directory:
                library = Library(Path(directory))
                assert library is not None
            return 0
        except Exception as error:
            # GUI mode has no console; stderr is useful for Python/manual runs.
            print(f"Runtime check failed: {error}", file=sys.stderr)
            return 1
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import Gtk  # noqa: F401
    except (ImportError, ValueError) as error:
        print("GTK 3/PyGObject is required. See README.md for installation:\n" + str(error), file=sys.stderr)
        return 2
    from .app import WordStudyApp
    return WordStudyApp().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
