"""Welcome screen shown when no project is open.

Provides New Project, Open Project, and Recent Projects actions with an
intentional, purposeful empty state instead of a blank editor.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QLinearGradient
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from star_engine.project import ProjectService
from star_studio.icons import icon
from star_studio.theme import COLORS

WINDOW_BG = COLORS["window"]
PANEL_BG = COLORS["panel"]
PANEL_ALT = COLORS["panel_soft"]
BORDER = COLORS["border"]
TEXT = COLORS["text"]
SECONDARY = COLORS["muted"]
MUTED = COLORS["muted"]
ACCENT = COLORS["accent"]
SUCCESS = COLORS["accent_strong"]


class RecentProjectItem(QListWidgetItem):
    """A list widget item representing a recently opened project."""

    def __init__(self, name: str, path: str) -> None:
        super().__init__(name)
        self._path = path
        self.setData(Qt.ItemDataRole.UserRole, path)
        self.setToolTip(path)


class WelcomeWidget(QWidget):
    """Welcome workspace with project actions and recent projects."""

    project_requested = Signal(Path)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("WelcomeWidget")
        self._build_ui()
        self._load_recent()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(12)

        # Header
        header = QWidget()
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(5)

        title = QLabel("Make a game")
        title.setObjectName("WelcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(24)
        font.setWeight(QFont.Weight.DemiBold)
        title.setFont(font)

        subtitle = QLabel("Use simple STAR words to create your own 2D game.")
        subtitle.setObjectName("WelcomeSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_font = QFont()
        subtitle_font.setPointSize(12)
        subtitle.setFont(subtitle_font)

        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        layout.addWidget(header)

        # Main actions row
        actions = QWidget()
        actions_layout = QHBoxLayout(actions)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(8)

        new_btn = QPushButton(icon("new-project"), "Make a New Game")
        new_btn.setObjectName("WelcomePrimaryButton")
        new_btn.setMinimumWidth(170)
        new_btn.setMinimumHeight(38)
        new_btn.clicked.connect(self._create_project)

        open_btn = QPushButton(icon("open-project"), "Open a Game")
        open_btn.setObjectName("WelcomeSecondaryButton")
        open_btn.setMinimumWidth(160)
        open_btn.setMinimumHeight(38)
        open_btn.clicked.connect(self._open_project)

        actions_layout.addWidget(new_btn)
        actions_layout.addWidget(open_btn)
        actions_layout.addStretch()
        layout.addWidget(actions)

        # Recent projects section
        recent_label = QLabel("Games you made before")
        recent_label.setObjectName("WelcomeSectionTitle")
        layout.addWidget(recent_label)

        self.recent_list = QListWidget()
        self.recent_list.setObjectName("WelcomeRecentList")
        self.recent_list.setAlternatingRowColors(True)
        self.recent_list.setMinimumHeight(90)
        self.recent_list.setMaximumHeight(180)
        self.recent_list.itemActivated.connect(self._open_recent_item)
        layout.addWidget(self.recent_list, stretch=1)

        # Empty state
        self.empty_label = QLabel("No games yet. Make your first game to begin.")
        self.empty_label.setObjectName("WelcomeEmptyLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

        examples_label = QLabel("Try a Ready-Made Game")
        examples_label.setObjectName("WelcomeSectionTitle")
        layout.addWidget(examples_label)

        examples = QFrame()
        examples.setObjectName("WelcomeExampleRow")
        examples_layout = QHBoxLayout(examples)
        examples_layout.setContentsMargins(0, 0, 0, 0)
        examples_layout.setSpacing(8)
        for name, path, description in (
            ("Star Adventure", "examples/star_adventure", "Move around and collect stars"),
            ("Star Blackjack", "examples/blackjack", "Learn a card game"),
        ):
            card = QPushButton(f"{name}\n{description}")
            card.setObjectName("WelcomeExampleCard")
            card.setMinimumHeight(50)
            card.clicked.connect(
                lambda checked=False, project_path=path: self._open_example(project_path)
            )
            examples_layout.addWidget(card)
        examples_layout.addStretch()
        layout.addWidget(examples)

        layout.addStretch()
    # ------------------------------------------------------------------ recent projects
    def _load_recent(self) -> None:
        settings = QSettings()
        raw = settings.value("studio/recent_projects", [])
        if isinstance(raw, str):
            import json
            try:
                raw = json.loads(raw)
            except Exception:
                raw = []
        if not isinstance(raw, list):
            raw = []

        self.recent_list.clear()
        valid = 0
        for record in raw:
            if not isinstance(record, dict):
                continue
            path_str = str(record.get("path", ""))
            name = str(record.get("name", Path(path_str).name))
            path = Path(path_str)
            if path.is_dir():
                item = RecentProjectItem(name, str(path))
                item.setIcon(icon("folder"))
                self.recent_list.addItem(item)
                valid += 1

        self.empty_label.setVisible(valid == 0)
        self.recent_list.setVisible(valid > 0)

    def _refresh_recent(self) -> None:
        self._load_recent()

    # ------------------------------------------------------------------ actions
    def _create_project(self) -> None:
        from star_studio.windows.project_manager import ProjectManagerDialog
        dialog = ProjectManagerDialog(self)
        if dialog.exec():
            if dialog.project is not None:
                self.project_requested.emit(dialog.project.root)

    def _open_project(self) -> None:
        from PySide6.QtWidgets import QFileDialog
        location = QFileDialog.getExistingDirectory(self, "Open Project")
        if location:
            path = Path(location)
            try:
                ProjectService().open(path)
                self.project_requested.emit(path)
            except Exception:
                pass

    def _open_example(self, relative_path: str) -> None:
        path = (Path(__file__).resolve().parents[2] / relative_path).resolve()
        if not path.is_dir():
            return
        try:
            ProjectService().open(path)
            self.project_requested.emit(path)
        except Exception:
            pass

    def _open_recent_item(self, item: QListWidgetItem) -> None:
        path_str = item.data(Qt.ItemDataRole.UserRole)
        if not path_str:
            return
        path = Path(path_str)
        if not path.is_dir():
            row = self.recent_list.row(item)
            self.recent_list.takeItem(row)
            self._save_recent()
            self.empty_label.setVisible(self.recent_list.count() == 0)
            return
        try:
            ProjectService().open(path)
            self.project_requested.emit(path)
        except Exception:
            pass

    def _save_recent(self) -> None:
        import json
        settings = QSettings()
        records = []
        for i in range(self.recent_list.count()):
            item = self.recent_list.item(i)
            records.append({
                "name": item.text(),
                "path": item.data(Qt.ItemDataRole.UserRole),
            })
        settings.setValue("studio/recent_projects", json.dumps(records[:10]))
