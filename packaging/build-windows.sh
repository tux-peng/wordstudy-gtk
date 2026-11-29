#!/usr/bin/env bash
# Execute in an MSYS2 UCRT64 shell on Windows.
set -euo pipefail
if [[ "${MSYSTEM:-}" != "UCRT64" ]]; then
  echo "Run this script in the MSYS2 UCRT64 shell." >&2
  exit 1
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
python -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk'
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm --clean packaging/wordstudy-windows.spec
[[ -f dist/WordStudyGTK/WordStudyGTK.exe ]] || {
  echo "Missing PyInstaller executable." >&2
  exit 1
}
# Include a minimal readme beside the portable app.
cat > dist/WordStudyGTK/README-Windows.txt <<'EOF'
WordStudy GTK — Windows portable build
Launch WordStudyGTK.exe in this folder.
Keep the entire folder together (including _internal); do not copy only the .exe.
Your modules, notes and preferences are kept under %LOCALAPPDATA%\WordStudyGTK.
This is an unsigned application: Windows may display an unknown-publisher warning.
EOF
echo "Bundle ready in dist/WordStudyGTK/"
