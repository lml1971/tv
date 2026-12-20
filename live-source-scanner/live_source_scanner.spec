# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：生成单文件、无控制台的 MaogeGuess.exe（含 OCR 台标识别）。"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH)
ASSETS = ROOT / "assets"

datas = [
    (str(ASSETS / "maoge.ico"), "assets"),
    (str(ASSETS / "maoge.png"), "assets"),
]
binaries = []
hiddenimports = ["scanner.gui", "scanner.seeds", "scanner.ocr"]

# OCR 依赖的第三方包（模型、DLL、数据文件）全部收进来，缺一个运行时就报错。
for package in ("rapidocr_onnxruntime", "onnxruntime", "cv2", "imageio_ffmpeg",
                "PIL", "numpy", "pyclipper", "shapely", "yaml"):
    try:
        pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    except Exception:  # noqa: BLE001 - 未安装的可选包直接跳过
        continue
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pandas", "matplotlib", "scipy",
        "PyQt5", "PySide2", "PySide6",
        "pytest", "setuptools", "pip",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MaogeGuess',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ASSETS / "maoge.ico"),
)
