import math
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor


def draw_grid(painter: QPainter, width: int, height: int, spacing: int = 32) -> None:
    painter.save()
    painter.setPen(QColor("#263244"))
    for x in range(0, width + 1, spacing):
        painter.drawLine(x, 0, x, height)
    for y in range(0, height + 1, spacing):
        painter.drawLine(0, y, width, y)
    painter.restore()
