# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [("ui/web", "ui/web")]
hiddenimports = [
    "webview.platforms.edgechromium",
    "pystray._win32",
    "matplotlib.backends.backend_agg",
]
for pkg in ("webview", "pythonnet", "clr_loader"):
    d, b, h = collect_all(pkg)
    datas += d
    hiddenimports += h
for pkg in ("docx", "pptx"):
    datas += collect_data_files(pkg)

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KBHub",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="icon.ico",
)
coll = COLLECT(exe, a.binaries, a.datas, name="KBHub")