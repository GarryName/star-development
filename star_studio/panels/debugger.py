"""Debugger panel showing runtime error information and diagnostics.

Breakpoint debugging and variable inspection are not implemented.
Runtime errors are shown here with source locations when available.
"""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout


class DebuggerPanel(QWidget):
    """Displays runtime error and diagnostic information."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setPlaceholderText("Runtime diagnostics will appear here when a project is running.")
        layout.addWidget(self.console)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(4)
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.console.clear)
        controls.addWidget(clear_btn)
        controls.addStretch()
        layout.addLayout(controls)

    def append_error(self, message: str) -> None:
        """Append a runtime error message with source location."""
        self.console.append(f'<span style="color:#E36B70;">[ERROR] {message}</span>')

    def append_info(self, message: str) -> None:
        """Append an informational message."""
        self.console.append(f'<span style="color:#A0A8B5;">[INFO] {message}</span>')
