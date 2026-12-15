# -*- mode: python ; coding: utf-8 -*-
# SPDX-FileCopyrightText: 2026 Ni_cO
# SPDX-License-Identifier: GPL-3.0-only
#
# Arma YO-Tengo.app para Mac con chip Apple. Se corre desde la raíz del proyecto:
#     pyinstaller --noconfirm mac/YoTengo-mac.spec
# Antes hacen falta build/bin.tar (yt-dlp, ffmpeg y deno), build/yotengo.icns y build/licencias-mac/.
# Ver .github/workflows/mac.yml, que hace todo eso.
import os
import re

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
APP = os.path.join(ROOT, "app")
BUILD = os.path.join(ROOT, "build")
with open(os.path.join(APP, "main.py"), encoding="utf-8") as f:
    VERSION = re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)
MIN_MACOS = "12.0"           # deno 2.9 pide macOS 12 (yt-dlp y ffmpeg andan desde el 11)

a = Analysis(
    [os.path.join(APP, "main_mac.py")],
    pathex=[APP],
    binaries=[],
    datas=[(os.path.join(APP, "ui"), "ui"),
           (os.path.join(ROOT, "LICENCIA.txt"), "."),
           (os.path.join(ROOT, "licencias"), "licencias"),
           (os.path.join(BUILD, "licencias-mac"), "licencias"),
           (os.path.join(BUILD, "bin.tar"), ".")],
    hiddenimports=["prueba_mac"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PIL", "tkinter", "clr", "clr_loader", "pythonnet"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="YoTengo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch="arm64",
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="YoTengo",
)
app = BUNDLE(
    coll,
    name="YO-Tengo.app",
    icon=os.path.join(BUILD, "yotengo.icns"),
    bundle_identifier="io.github.skybar10.yotengo",
    version=VERSION,
    info_plist={
        "CFBundleName": "YO-Tengo",
        "CFBundleDisplayName": "YO-Tengo",
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "CFBundleDevelopmentRegion": "es",
        "CFBundleLocalizations": ["es"],
        "NSHumanReadableCopyright": "© 2026 Ni_cO · GPL v3",
        "LSMinimumSystemVersion": MIN_MACOS,
        "LSApplicationCategoryType": "public.app-category.music",
        "NSHighResolutionCapable": True,
        "NSRequiresAquaSystemAppearance": False,
        "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
    },
)
