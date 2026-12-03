from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray
from PySide6.QtWidgets import QApplication

from star_studio.windows.main_window import MainWindow
from star_studio.theme import apply_star_theme


class StarStudioApplication(QApplication):
    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self.setApplicationName("STAR Studio")
        self.setOrganizationName("STAR Technologies")
        apply_star_theme(self)
        self._windows: list[MainWindow] = []

    def create_window(self, project: Path | None = None) -> "MainWindow":
        window = MainWindow(project)
        self._windows.append(window)
        window.destroyed.connect(lambda _=None: self._forget(window))
        return window

    def _forget(self, window: "MainWindow") -> None:
        if window in self._windows:
            self._windows.remove(window)
