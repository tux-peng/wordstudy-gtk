#!/usr/bin/env bash
# Run with standard Windows Python and Git Bash (no MSYS2 required).
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
python -c 'import sys, wx, wx.stc, wx.html; assert sys.platform == "win32", "Use native Windows Python"'
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm --clean packaging/wordstudy-windows.spec
[[ -f dist/WordStudy/WordStudy.exe ]] || {
  echo "Missing PyInstaller executable." >&2
  exit 1
}
cat > dist/WordStudy/README-Windows.txt <<'EOF'
WordStudy — Windows portable build
Launch WordStudy.exe in this folder.
Keep the entire folder together (including _internal); do not copy only the .exe.
Your modules, notes and preferences are kept under %LOCALAPPDATA%\WordStudyGTK.
This is an unsigned application: Windows may display an unknown-publisher warning.
EOF
echo "Bundle ready in dist/WordStudy/"
