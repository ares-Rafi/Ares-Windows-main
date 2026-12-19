# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Konfiguration fuer Ares (Windows). Aufruf: pyinstaller ares.spec --noconfirm
from PyInstaller.utils.hooks import collect_all

datas = [("ui", "ui"), ("assets", "assets")]
binaries = []
hiddenimports = ["clr"]

# Pakete mit Zusatzdateien (WebView2-DLLs, .NET-Brücke, Gemini-Client) vollständig einsammeln.
for paket in ("webview", "pythonnet", "clr_loader", "google.genai", "certifi"):
    try:
        d, b, h = collect_all(paket)
    except Exception:
        continue
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["ares_app.py"],
    pathex=[],
    binaries=binaries,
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
    name="Ares",
    debug=False,
    strip=False,
    upx=False,
    console=False,          # keine Konsole; Fehler landen in %APPDATA%\Ares\Ares.log
    icon="assets/icon.ico",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Ares",
)
