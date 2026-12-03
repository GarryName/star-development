from pathlib import Path
import json
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QRadioButton,
    QButtonGroup,
)
from PySide6.QtCore import QSettings
from PySide6.QtCore import Qt

from star_engine.project import ProjectService


class ProjectManagerDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Make a New Game")
        self.project = None
        self.recent = QListWidget()
        self.recent.itemDoubleClicked.connect(self._open_recent)
        self._load_recent()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Make a new game or open one you made before"))
        layout.addWidget(self.recent)
        form = QFormLayout()
        self.name = QLineEdit("MyGame")
        self.location = QLineEdit(str(Path.cwd()))
        self.language = QComboBox()
        self.language.addItems(("STAR (Recommended)", "Python (Advanced)"))
        form.addRow("Game name", self.name)
        form.addRow("Save folder", self.location)
        form.addRow("How should it be written?", self.language)
        layout.addLayout(form)
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        buttons = QHBoxLayout()
        buttons.addWidget(browse)
        create = QPushButton("Create")
        open_project = QPushButton("Open")
        create.clicked.connect(self._create)
        open_project.clicked.connect(self._open)
        buttons.addWidget(create)
        buttons.addWidget(open_project)
        layout.addLayout(buttons)

    def _load_recent(self) -> None:
        settings = QSettings()
        raw = settings.value("studio/recent_projects", [])
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                raw = []
        if not isinstance(raw, list):
            raw = []
        self.recent.clear()
        for item in raw:
            if not isinstance(item, dict):
                continue
            path = Path(str(item.get("path", "")))
            name = str(item.get("name", path.name))
            recent_item = QListWidgetItem(f"{name}\n{path}")
            recent_item.setData(0x0100, str(path))
            self.recent.addItem(recent_item)
        if self.recent.count() == 0:
            empty = QListWidgetItem("No recent projects")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(empty)

    def _open_recent(self, item: QListWidgetItem) -> None:
        path = Path(item.data(0x0100) or "")
        if not path.is_dir():
            self.recent.takeItem(self.recent.row(item))
            self._save_recent([])
            return
        try:
            self.project = ProjectService().open(path)
            self.accept()
        except Exception:
            self.recent.takeItem(self.recent.row(item))

    def _remember(self, project) -> None:
        settings = QSettings()
        raw = settings.value("studio/recent_projects", [])
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                raw = []
        records = [
            record for record in (raw if isinstance(raw, list) else [])
            if isinstance(record, dict)
        ]
        records = [record for record in records if str(record.get("path", "")) != str(project.root)]
        records.insert(0, {"name": project.settings.name, "path": str(project.root)})
        settings.setValue("studio/recent_projects", json.dumps(records[:10]))

    def _save_recent(self, records: list[dict]) -> None:
        QSettings().setValue("studio/recent_projects", json.dumps(records[:10]))

    def _browse(self) -> None:
        location = QFileDialog.getExistingDirectory(self, "Project location", self.location.text())
        if location:
            self.location.setText(location)

    def _open(self) -> None:
        location = QFileDialog.getExistingDirectory(self, "Open project", self.location.text())
        if location:
            self.project = ProjectService().open(location)
            self._remember(project=self.project)
            self.accept()

    def _create(self) -> None:
        target = Path(self.location.text()) / self.name.text()
        name = self.name.text().strip()
        if not name:
            return
        target = Path(self.location.text()).expanduser().resolve() / name
        self.project = ProjectService().create(
            target,
            name=name,
            scripting_language=(
                "python"
                if self.language.currentText().startswith("Python")
                else "star"
            ),
        )
        self._remember(project=self.project)
        self.accept()
