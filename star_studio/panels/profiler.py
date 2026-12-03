"""Live runtime metrics, frame-time history, budgets, and CSV export."""
from __future__ import annotations

import csv
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QFileDialog,
    QDoubleSpinBox,
    QGridLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
)


class FrameTimeGraph(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.samples: list[float] = []
        self.setMinimumHeight(72)

    def add_sample(self, value: float) -> None:
        self.samples.append(max(0.0, float(value)))
        self.samples = self.samples[-120:]
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#12171b"))
        if len(self.samples) < 2:
            painter.setPen(QColor("#7d8996"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Frame-time history")
            return
        maximum = max(max(self.samples), 16.67, 1)
        points = [
            (
                round(index * (self.width() - 1) / max(1, len(self.samples) - 1)),
                round(self.height() - 2 - value / maximum * (self.height() - 4)),
            )
            for index, value in enumerate(self.samples)
        ]
        painter.setPen(QPen(QColor("#f0b74a"), 2))
        for first, second in zip(points, points[1:]):
            painter.drawLine(*first, *second)


class ProfilerPanel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        from PySide6.QtCore import QSettings

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        self.empty_label = QLabel("Run a project to collect frame and memory statistics.")
        self.empty_label.setObjectName("ProfilerEmptyLabel")
        layout.addWidget(self.empty_label)

        budget_row = QHBoxLayout()
        budget_row.addWidget(QLabel("Frame budget"))
        self.budget = QDoubleSpinBox()
        self.budget.setRange(1, 1000)
        self.budget.setDecimals(2)
        self.budget.setSuffix(" ms")
        self.budget.setValue(float(QSettings().value("studio/frame_budget_ms", 16.67)))
        self.budget.valueChanged.connect(
            lambda value: QSettings().setValue("studio/frame_budget_ms", value)
        )
        budget_row.addWidget(self.budget)
        self.budget_status = QLabel("Waiting for runtime")
        budget_row.addWidget(self.budget_status)
        budget_row.addStretch()
        export = QPushButton("Export CSV...")
        export.clicked.connect(self.export_csv)
        budget_row.addWidget(export)
        layout.addLayout(budget_row)

        self.budget_bar = QProgressBar()
        self.budget_bar.setRange(0, 200)
        self.budget_bar.setTextVisible(False)
        self.budget_bar.setMaximumHeight(8)
        layout.addWidget(self.budget_bar)
        self.graph = FrameTimeGraph(self)
        layout.addWidget(self.graph)

        self.metrics_widget = QWidget()
        metrics_layout = QGridLayout(self.metrics_widget)
        metrics_layout.setContentsMargins(0, 0, 0, 0)
        metrics_layout.setSpacing(6)
        self._labels: dict[str, QLabel] = {}
        self._create_metric_row(metrics_layout, 0, "Frame Time", "frame_ms", "ms")
        self._create_metric_row(metrics_layout, 1, "FPS", "fps", "")
        self._create_metric_row(metrics_layout, 2, "P95 Frame", "p95_ms", "ms")
        self._create_metric_row(metrics_layout, 3, "Parse Time", "parse_ms", "ms")
        self._create_metric_row(metrics_layout, 4, "Callback Count", "callback_count", "")
        self._create_metric_row(metrics_layout, 5, "Python Heap", "python_heap", "MiB")
        self._create_metric_row(metrics_layout, 6, "Asset Cache", "asset_cache", "MiB")
        self._create_metric_row(metrics_layout, 7, "Objects / Components", "entities", "")
        self.metrics_widget.hide()
        layout.addWidget(self.metrics_widget)
        layout.addStretch()
        self._csv_rows: list[tuple[float, float, float, int]] = []

    def _create_metric_row(self, layout: QGridLayout, row: int, name: str, key: str, unit: str) -> None:
        name_label = QLabel(name)
        value_label = QLabel("--")
        unit_label = QLabel(unit)
        layout.addWidget(name_label, row, 0)
        layout.addWidget(value_label, row, 1)
        layout.addWidget(unit_label, row, 2)
        self._labels[key] = value_label

    @staticmethod
    def _mib(value: int) -> str:
        return f"{value / (1024 * 1024):.2f}"

    def set_metrics(self, statistics, memory_snapshot) -> None:
        self.empty_label.hide()
        self.metrics_widget.show()
        if statistics is not None:
            frame_ms = float(statistics.average_frame_ms)
            fps = float(statistics.average_fps)
            p95 = float(statistics.p95_frame_ms)
            callbacks = int(getattr(statistics, "callback_count", statistics.frames))
            self._set_value("frame_ms", f"{frame_ms:.2f}")
            self._set_value("fps", f"{fps:.1f}")
            self._set_value("p95_ms", f"{p95:.2f}")
            self._set_value(
                "parse_ms",
                f"{float(getattr(statistics, 'parse_seconds', 0.0)) * 1000:.2f}",
            )
            self._set_value("callback_count", str(callbacks))
            self.graph.add_sample(frame_ms)
            self.budget_bar.setValue(min(200, round(frame_ms / self.budget.value() * 100)))
            over_budget = frame_ms > self.budget.value()
            self.budget_status.setText("Over budget" if over_budget else "Within budget")
            self.budget_status.setStyleSheet(
                f"color: {'#E36B70' if over_budget else '#9ad49b'}"
            )
            self._csv_rows.append((frame_ms, fps, p95, callbacks))
        if memory_snapshot is not None:
            self._set_value("python_heap", self._mib(memory_snapshot.python_current_bytes))
            self._set_value("asset_cache", self._mib(memory_snapshot.asset_cache_bytes))
            self._set_value(
                "entities",
                f"{memory_snapshot.active_game_objects} / {memory_snapshot.active_components}",
            )

    def _set_value(self, key: str, text: str) -> None:
        label = self._labels.get(key)
        if label is not None:
            label.setText(text)

    def export_csv(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Profiler Data", "star-profiler.csv", "CSV files (*.csv)"
        )
        if not filename:
            return
        try:
            with Path(filename).open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(("average_frame_ms", "average_fps", "p95_frame_ms", "callback_count"))
                writer.writerows(self._csv_rows)
        except OSError as exc:
            window = self.parent()
            if hasattr(window, "output"):
                window.output.append_output(f"Error exporting profiler CSV: {exc}")

    def clear(self) -> None:
        self.empty_label.show()
        self.metrics_widget.hide()
        self.budget_status.setText("Waiting for runtime")
        self.budget_bar.setValue(0)
        self.graph.samples.clear()
        self.graph.update()
        self._csv_rows.clear()
        for value_label in self._labels.values():
            value_label.setText("--")
