# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project_root = Path(SPEC).resolve().parent

analysis = Analysis(
    [str(project_root / "star_studio_launcher.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / "star_studio" / "icons"), "star_studio/icons"),
    ],
    hiddenimports=[
        "star_studio",
        "star_studio.theme",
        "star_studio.icons",
        "star_studio.icons.icon_helper",
        "star_studio.windows",
        "star_studio.panels",
        "star_studio.viewport",
        "star_studio.services",
    ],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="STAR Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
