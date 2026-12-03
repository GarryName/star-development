from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QComboBox,
    QHBoxLayout,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class OutputPanel(QWidget):
    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self._records: list[tuple[str, str, str]] = []
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.filter = QComboBox()
        self.filter.setObjectName("OutputSeverityFilter")
        self.filter.addItems(("All messages", "Info", "Warning", "Error"))
        self.filter.currentTextChanged.connect(self._render)
        controls.addWidget(self.filter)
        clear = QPushButton("Clear")
        clear.clicked.connect(self.clear)
        controls.addWidget(clear)
        export = QPushButton("Export Log...")
        export.clicked.connect(self.export_log)
        controls.addWidget(export)
        controls.addStretch()
        layout.addLayout(controls)
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setObjectName("OutputConsole")
        layout.addWidget(self.console)

    def append_output(self, text: str, level: str | None = None) -> None:
        lowered = text.casefold()
        if level is None:
            if "error" in lowered or "failed" in lowered:
                level = "Error"
            elif "warning" in lowered or "invalid" in lowered:
                level = "Warning"
            else:
                level = "Info"
        if level not in {"Info", "Warning", "Error"}:
            raise ValueError("Output level must be Info, Warning, or Error")
        timestamp = datetime.now().astimezone().strftime("%H:%M:%S")
        self._records.append((timestamp, level, str(text)))
        self._render()

    def _render(self, *_args) -> None:
        selected = self.filter.currentText() if hasattr(self, "filter") else "All messages"
        colors = {"Info": "#A0A8B5", "Warning": "#E7B75B", "Error": "#E36B70"}
        visible = [
            record for record in self._records
            if selected == "All messages" or selected == record[1]
        ]
        lines = [
            f'<span style="color:#727D8A">[{timestamp}]</span> '
            f'<span style="color:{colors[level]}">[{level.upper()}] '
            f'{html.escape(message)}</span>'
            for timestamp, level, message in visible
        ]
        self.console.setHtml("<br>".join(lines))
        cursor = self.console.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.console.setTextCursor(cursor)

    def clear(self) -> None:
        self._records.clear()
        self.console.clear()

    def export_log(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Output Log", "star-studio.log", "Log files (*.log *.txt);;All files (*)"
        )
        if not filename:
            return
        path = Path(filename)
        try:
            path.write_text(
                "\n".join(
                    f"[{timestamp}] [{level.upper()}] {message}"
                    for timestamp, level, message in self._records
                ) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            self.parent().output.append_output(f"Error exporting log: {exc}")
