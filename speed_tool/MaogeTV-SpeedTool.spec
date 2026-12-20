# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-file build for the Windows desktop tool."""
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
SCRIPT = ROOT / "speed_tool" / "maoge_speedtool.py"
ASSETS = ROOT / "speed_tool" / "assets"
DATA_FILES = [
    (str(ROOT / "scripts"), "scripts"),
    (str(ROOT / "channel_alias.txt"), "."),
    (str(ROOT / "channel_groups.txt"), "."),
    (str(ROOT / "group_blacklist.txt"), "."),
    (str(ROOT / "name_blacklist.txt"), "."),
    (str(ROOT / "logo_index.txt"), "."),
    (str(ASSETS / "maoge.ico"), "assets"),
    (str(ASSETS / "maoge.png"), "assets"),
]

a = Analysis(
    [str(SCRIPT)],
    pathex=[str(ROOT / "scripts")],
    binaries=[],
    datas=DATA_FILES,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="MaogeTV-SpeedTool",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ASSETS / "maoge.ico"),
)
