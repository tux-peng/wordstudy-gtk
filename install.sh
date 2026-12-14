#!/usr/bin/env bash
# Install WordStudy using pipx or an isolated pip virtual environment.
# Requires system wxPython (e.g. on Artix: pacman -S python-wxpython wxwidgets-gtk3).
set -euo pipefail

METHOD="${1:-pipx}"
SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-/usr/bin/python3}"
VENV_DIR="${VENV_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/wordstudy-gtk-venv}"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APPLICATIONS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
ICON_NAME="org.wordstudy.WordStudyGTK"
ICON_SOURCE="$SOURCE_DIR/packaging/$ICON_NAME.svg"

usage() {
    printf 'Usage: %s [pip|pipx] [--no-desktop]\n' "$0"
    printf '  pip   Install into a private venv under %s\n' "$VENV_DIR"
    printf '  pipx  Install as a pipx-managed application (default)\n'
    exit 2
}

[[ "$METHOD" == pip || "$METHOD" == pipx ]] || usage
[[ "${2:-}" == "" || "${2:-}" == "--no-desktop" ]] || usage
[[ -x "$PYTHON" ]] || { echo "Python not found: $PYTHON" >&2; exit 1; }

if ! "$PYTHON" -c 'import wx, wx.stc, wx.html; assert wx.VERSION[:2] >= (4, 2)' 2>/dev/null; then
    cat >&2 <<'ERROR'
System wxPython 4.2+ bindings are unavailable for the selected Python.
Artix/Arch: sudo pacman -S python python-wxpython wxwidgets-gtk3
Debian/Ubuntu: sudo apt install python3-wxgtk4.0 python3-venv
Fedora: sudo dnf install python3-wxpython4
Use a system Python that can import wx (normally /usr/bin/python3).
ERROR
    exit 1
fi

mkdir -p "$BIN_DIR"
if [[ "$METHOD" == "pipx" ]]; then
    command -v pipx >/dev/null || {
        echo "pipx not installed. On Artix/Arch: sudo pacman -S python-pipx" >&2
        exit 1
    }
    # --system-site-packages makes distro-provided wxPython visible in the venv.
    PIPX_BIN_DIR="$BIN_DIR" pipx install --python "$PYTHON" --system-site-packages --force "$SOURCE_DIR"
    LAUNCH="$BIN_DIR/wordstudy"
else
    "$PYTHON" -m venv --system-site-packages "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install --upgrade "$SOURCE_DIR"
    LAUNCH="$VENV_DIR/bin/wordstudy"
    # Retain wrappers for all three command names.
    for command in wordstudy wordstudy-gtk wordstudy-wx; do
        cat > "$BIN_DIR/$command" <<EOF
#!/bin/sh
exec "$LAUNCH" "\$@"
EOF
        chmod +x "$BIN_DIR/$command"
    done
fi

if [[ "${2:-}" != "--no-desktop" ]]; then
    mkdir -p "$APPLICATIONS_DIR" "$ICON_DIR"
    install -m 0644 "$ICON_SOURCE" "$ICON_DIR/$ICON_NAME.svg"
    # Use a themed icon name so the desktop environment can resolve it at any scale.
    sed -e "s|^Exec=.*|Exec=$LAUNCH|" \
        -e "s|^Icon=.*|Icon=$ICON_NAME|" \
        "$SOURCE_DIR/packaging/org.wordstudy.WordStudyGTK.desktop" \
        > "$APPLICATIONS_DIR/$ICON_NAME.desktop"
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
    fi
fi
printf '\nInstalled WordStudy via %s.\nLaunch: %s\n' "$METHOD" "$LAUNCH"
printf 'Ensure %s is included in your PATH for the wordstudy command.\n' "$BIN_DIR"
