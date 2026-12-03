from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QImageReader, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QInputDialog,
    QMenu,
    QMessageBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    QLineEdit,
    QLabel,
)

from star_studio.icons import icon

PATH_ROLE = Qt.ItemDataRole.UserRole


class AssetTree(QTreeWidget):
    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.setAcceptDrops(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.DropOnly)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        sources = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        self.panel.import_paths(sources)
        event.acceptProposedAction()


class FilesystemPanel(QWidget):
    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self.main_window = main_window
        self.project = None
        self._file_paths: dict[str, Path] = {}
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter project files")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)
        self.tree = AssetTree(self)
        self.tree.setHeaderLabels(["Project Files"])
        self.tree.itemDoubleClicked.connect(self._open_item)
        self.tree.customContextMenuRequested.connect(self._context_menu)
        self.tree.currentItemChanged.connect(self._show_file_info)
        layout.addWidget(self.tree)
        self.info = QLabel("Drop files here to import them into the project.")
        self.info.setWordWrap(True)
        self.info.setObjectName("AssetInfo")
        layout.addWidget(self.info)

    def load_project(self, project) -> None:
        self.project = project
        self._rebuild()

    def _rebuild(self) -> None:
        self.tree.clear()
        self._file_paths.clear()
        if self.project is None:
            self.info.setText("Open a project to browse assets.")
            return
        root = QTreeWidgetItem([self.project.root.name])
        root.setData(0, PATH_ROLE, str(self.project.root))
        root.setIcon(0, icon("folder"))
        self.tree.addTopLevelItem(root)
        directory_items: dict[Path, QTreeWidgetItem] = {self.project.root: root}
        ignored_parts = {".git", ".venv", "__pycache__", "node_modules"}
        paths = sorted(
            (
                path for path in self.project.root.rglob("*")
                if not any(part in ignored_parts or part.startswith(".") for part in path.relative_to(self.project.root).parts)
            ),
            key=lambda path: (len(path.relative_to(self.project.root).parts), str(path).casefold()),
        )
        for path in paths:
            parent = directory_items.get(path.parent)
            if parent is None:
                continue
            item = QTreeWidgetItem([path.name])
            item.setData(0, PATH_ROLE, str(path))
            if path.is_dir():
                item.setIcon(0, icon("folder"))
                directory_items[path] = item
            else:
                self._file_paths[str(path)] = path
                if path.suffix.casefold() in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}:
                    image = QImageReader(str(path))
                    image.setAutoTransform(True)
                    size = image.size()
                    if size.isValid():
                        item.setToolTip(0, f"{size.width()} × {size.height()} px")
                    image_data = image.read()
                    if not image_data.isNull():
                        item.setIcon(0, QIcon(QPixmap.fromImage(image_data).scaled(
                            24, 24, Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )))
            parent.addChild(item)
        root.setExpanded(True)
        self._filter(self.search.text())

    def import_paths(self, paths: list[Path]) -> None:
        if self.project is None:
            self._report_error("Open a project before importing assets.")
            return
        asset_root = self.project.root / "assets"
        asset_root.mkdir(parents=True, exist_ok=True)
        imported = 0
        skipped: list[str] = []
        for source in paths:
            try:
                if not source.is_file():
                    skipped.append(f"{source}: choose files, not folders.")
                    continue
                digest = self._file_digest(source)
                duplicate = next(
                    (
                        target for target in asset_root.rglob("*")
                        if target.is_file() and self._file_digest(target) == digest
                    ),
                    None,
                )
                if duplicate is not None:
                    skipped.append(f"{source.name}: identical to {duplicate.relative_to(self.project.root)}.")
                    continue
                target = asset_root / source.name
                suffix = 2
                while target.exists():
                    target = asset_root / f"{source.stem} ({suffix}){source.suffix}"
                    suffix += 1
                shutil.copy2(source, target)
                imported += 1
            except OSError as exc:
                skipped.append(f"{source}: {exc}")
        self._rebuild()
        if imported:
            self.main_window.output.append_output(f"Imported {imported} asset(s).")
        for message in skipped:
            self.main_window.output.append_output(f"Asset import warning: {message}")
        self.info.setText(
            f"Imported {imported} asset(s)." if imported else
            (skipped[0] if skipped else "No files imported.")
        )

    @staticmethod
    def _file_digest(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    def _filter(self, text: str) -> None:
        needle = text.casefold()
        visible: dict[QTreeWidgetItem, bool] = {}
        iterator = self._iter_items()
        for item in reversed(iterator):
            own_match = not needle or needle in item.text(0).casefold()
            child_match = any(
                visible.get(item.child(index), False)
                for index in range(item.childCount())
            )
            match = own_match or child_match
            visible[item] = match
            item.setHidden(not match)
            if needle and child_match:
                item.setExpanded(True)

    def _iter_items(self) -> list[QTreeWidgetItem]:
        items = []
        stack = [
            self.tree.topLevelItem(index)
            for index in range(self.tree.topLevelItemCount())
        ]
        while stack:
            item = stack.pop()
            items.append(item)
            stack.extend(item.child(index) for index in range(item.childCount()))
        return items

    def _open_item(self, item, _column: int) -> None:
        raw_path = item.data(0, PATH_ROLE)
        if not raw_path:
            return
        path = Path(raw_path)
        if path.is_dir():
            item.setExpanded(not item.isExpanded())
        elif path.suffix.casefold() in {".st", ".py", ".txt", ".json"}:
            self.main_window.script_editor.open_file(path)
            self.main_window.editor_center.setCurrentWidget(self.main_window.script_editor)
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _context_menu(self, position) -> None:
        item = self.tree.itemAt(position)
        menu = QMenu(self)
        import_action = menu.addAction("Import Files...")
        import_action.triggered.connect(self._choose_imports)
        validate_action = menu.addAction("Validate Asset References")
        validate_action.triggered.connect(self.validate_references)
        if item is not None:
            raw_path = item.data(0, PATH_ROLE)
            path = Path(raw_path) if raw_path else None
            if path is not None and path.is_file():
                menu.addSeparator()
                menu.addAction("Open", lambda: self._open_item(item, 0))
                menu.addAction("Show File Information", lambda: self._show_file_info(item, None))
                if path.is_relative_to(self.project.root / "assets"):
                    menu.addAction("Tag Asset...", lambda: self._tag_asset(path))
                    menu.addAction("Find References", lambda: self.find_references(path))
                    menu.addAction("Delete Asset...", lambda: self._delete_asset(path))
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def _choose_imports(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Import Project Assets")
        if files:
            self.import_paths([Path(file) for file in files])

    def _show_file_info(self, item, _previous) -> None:
        if item is None:
            return
        raw_path = item.data(0, PATH_ROLE)
        path = Path(raw_path) if raw_path else None
        if path is None or not path.is_file():
            return
        try:
            size = path.stat().st_size
            details = [f"{path.name} · {size:,} bytes"]
            if path.suffix.casefold() in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}:
                image_size = QImageReader(str(path)).size()
                if image_size.isValid():
                    details.append(f"{image_size.width()} × {image_size.height()} px")
            tags = QSettings().value(f"studio/asset_tags/{path}", "", type=str)
            if tags:
                details.append(f"Tags: {tags}")
            self.info.setText("  |  ".join(details))
        except OSError as exc:
            self._report_error(f"Could not inspect {path}: {exc}")

    def _tag_asset(self, path: Path) -> None:
        current = QSettings().value(f"studio/asset_tags/{path}", "", type=str)
        value, accepted = QInputDialog.getText(self, "Asset Tags", "Tags (comma-separated):", text=current)
        if accepted:
            QSettings().setValue(f"studio/asset_tags/{path}", value.strip())
            self._show_file_info(self.tree.currentItem(), None)

    def find_references(self, path: Path) -> list[Path]:
        if self.project is None:
            return []
        relative = path.relative_to(self.project.root).as_posix()
        references = []
        for source in self.project.root.rglob("*"):
            if not source.is_file() or source.suffix.casefold() not in {".json", ".st", ".py"}:
                continue
            if any(part.startswith(".") or part in {"__pycache__", "node_modules"} for part in source.relative_to(self.project.root).parts):
                continue
            try:
                if relative in source.read_text(encoding="utf-8"):
                    references.append(source)
            except (OSError, UnicodeError):
                continue
        return references

    def validate_references(self) -> list[str]:
        if self.project is None:
            return []
        problems = []
        for scene_path in (self.project.root / "scenes").glob("*.json"):
            try:
                data = json.loads(scene_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                problems.append(f"{scene_path.name}: {exc}")
                continue
            for obj in data.get("objects", []):
                for component in obj.get("components", []):
                    props = component.get("properties", {})
                    for key in ("image_path", "tileset_path", "audio_path", "font_path"):
                        asset = props.get(key)
                        if not asset:
                            continue
                        try:
                            from star_engine.resources.asset_manager import AssetManager
                            AssetManager(self.project.root).resolve_asset_path(
                                asset, require_exists=True
                            )
                        except Exception as exc:
                            problems.append(
                                f"{obj.get('name', 'Object')} / {component.get('type', 'Component')} "
                                f"{key}: {exc}"
                            )
        if problems:
            for problem in problems:
                self.main_window.output.append_output(f"Asset error: {problem}")
            self.main_window.statusBar().showMessage(
                f"Found {len(problems)} missing or invalid asset reference(s).", 5000
            )
        else:
            self.main_window.output.append_output("Asset references validated: no problems found.")
            self.main_window.statusBar().showMessage("Asset references are valid.", 3000)
        return problems

    def _delete_asset(self, path: Path) -> None:
        answer = QMessageBox.question(
            self, "Delete Asset", f"Delete {path.name}? This cannot be undone."
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            path.unlink()
            QSettings().remove(f"studio/asset_tags/{path}")
            self._rebuild()
        except OSError as exc:
            self._report_error(f"Could not delete asset {path}: {exc}")

    def _report_error(self, message: str) -> None:
        self.main_window.output.append_output(f"Asset error: {message}")
        self.main_window.statusBar().showMessage(message, 6000)
