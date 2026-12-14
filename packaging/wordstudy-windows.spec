"""Build the wxPython WordStudy portable application with PyInstaller."""
from pathlib import Path

root = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(root / "packaging" / "windows_entry.py")],
    pathex=[str(root)],
    binaries=[],
    datas=[(str(root / "packaging" / "org.wordstudy.WordStudyGTK.svg"), "assets")],
    hiddenimports=["wx.stc", "wx.html"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["gi"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="WordStudy",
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
    name="WordStudy",
)
