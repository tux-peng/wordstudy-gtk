"""Experimental wxPython entry point (no GTK/PyGObject import)."""
from __future__ import annotations

import sys


def main() -> int:
    try:
        from .wx_app import main as start
    except ImportError as exc:
        if exc.name == "wx" or (exc.name or "").startswith("wx."):
            print(
                "wxPython is required. On Artix/Arch install python-wxpython "
                "and wxwidgets-gtk3, then run wordstudy-wx again. "
                "On Windows/macOS use: python -m pip install '.[wx]'",
                file=sys.stderr,
            )
            return 2
        raise
    return start()


if __name__ == "__main__":
    raise SystemExit(main())
