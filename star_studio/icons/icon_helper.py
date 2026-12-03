"""Load SVG icons bundled with STAR Studio.

All icons are local SVG files. No external network resources are used at runtime.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon

_ICON_DIR = Path(__file__).resolve().parent

_ICON_MAP: dict[str, str] = {
    "new-project": "new-project.svg",
    "open-project": "open-project.svg",
    "save": "save.svg",
    "undo": "undo.svg",
    "redo": "redo.svg",
    "select": "select.svg",
    "move": "move.svg",
    "rotate": "rotate.svg",
    "scale": "scale.svg",
    "play": "play.svg",
    "pause": "pause.svg",
    "stop": "stop.svg",
    "restart": "restart.svg",
    "add-object": "add-object.svg",
    "delete": "delete.svg",
    "component": "component.svg",
    "grid": "grid.svg",
    "camera": "camera.svg",
    "folder": "folder.svg",
    "file": "file.svg",
    "refresh": "refresh.svg",
    "info": "info.svg",
    "warning": "warning.svg",
    "error": "error.svg",
    "settings": "settings.svg",
    "help": "help.svg",
    "about": "about.svg",
    "close": "close.svg",
    "collapse": "collapse.svg",
    "expand": "expand.svg",
}


def icon(name: str) -> QIcon:
    """Return a QIcon for the given logical icon name."""
    filename = _ICON_MAP.get(name)
    if filename is None:
        return QIcon()
    path = _ICON_DIR / filename
    if path.is_file():
        return QIcon(str(path))
    return QIcon()


def available_icons() -> list[str]:
    """Return all known icon names."""
    return sorted(_ICON_MAP)
