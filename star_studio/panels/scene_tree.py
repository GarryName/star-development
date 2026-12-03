from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon
from PySide6.QtWidgets import (
    QLabel,
    QMenu,
    QInputDialog,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    QLineEdit,
)

from star_studio.icons import icon
from star_studio.theme import COLORS

# Per-row colors for active/inactive states
ACTIVE_BG = COLORS["panel_soft"]
INACTIVE_BG = COLORS["panel"]
SELECTED_BG = COLORS["selection"]

class SceneTreeWidget(QTreeWidget):
    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel

    def dropEvent(self, event) -> None:
        source_items = self.selectedItems()
        if not source_items or self.panel.scene is None:
            event.ignore()
            return
        source_id = source_items[0].data(0, Qt.ItemDataRole.UserRole)
        target_item = self.itemAt(event.position().toPoint())
        target_id = target_item.data(0, Qt.ItemDataRole.UserRole) if target_item else None
        if source_id == target_id or (
            target_id is not None and self.panel.scene.has_cycle(source_id, target_id)
        ):
            self.panel.main_window.statusBar().showMessage(
                "That parent change would create a hierarchy cycle.", 4000
            )
            event.ignore()
            return
        self.panel.main_window.set_parent(source_id, target_id)
        event.acceptProposedAction()


class SceneTreePanel(QWidget):
    selection_changed = Signal(object)

    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self.main_window = main_window
        self.project = None
        self.scene = None
        self._item_by_id: dict[str, QTreeWidgetItem] = {}
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter scene objects")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)
        self.tree = SceneTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.tree.setDragDropMode(QTreeWidget.InternalMove)
        self.tree.setDefaultDropAction(Qt.MoveAction)
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.tree)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)

        self.empty_label = QLabel("No objects in scene. Create your first object.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet(
            f"color: {COLORS['muted']}; font-style: italic; padding: 12px;"
        )
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

    def _filter(self, text: str) -> None:
        needle = text.casefold()
        visible_ids = set()
        for item_id, item in self._item_by_id.items():
            obj = self.scene.get_object(item_id) if self.scene is not None else None
            searchable = [item.text(0)]
            if obj is not None:
                searchable.extend(obj.tags)
            if not needle or any(needle in value.casefold() for value in searchable):
                visible_ids.add(item_id)
                parent = item.parent()
                while parent is not None:
                    parent_id = parent.data(0, Qt.ItemDataRole.UserRole)
                    if parent_id is not None:
                        visible_ids.add(parent_id)
                    parent = parent.parent()
        for item_id, item in self._item_by_id.items():
            item.setHidden(item_id not in visible_ids)

    def load_project(self, project) -> None:
        self.project = project
        if project is None:
            self.set_scene(None)
            return
        try:
            from star_studio.services.scene_service import SceneModel
            scene = SceneModel.load(project, project.settings.entry_scene)
        except Exception:
            from star_studio.services.scene_service import SceneModel
            scene = SceneModel(project.settings.entry_scene)
        self.set_scene(scene)

    def set_scene(self, scene) -> None:
        self.scene = scene
        self._rebuild_tree()

    def _rebuild_tree(self) -> None:
        expanded_ids = {
            object_id for object_id, item in self._item_by_id.items() if item.isExpanded()
        }
        self.tree.clear()
        self._item_by_id.clear()
        if self.scene is None:
            self.tree.hide()
            self.empty_label.show()
            return
        root_count = len(self.scene.root_objects())
        if root_count == 0:
            self.tree.hide()
            self.empty_label.show()
        else:
            self.tree.show()
            self.empty_label.hide()
            for obj in self.scene.root_objects():
                self._add_item(obj)
            for object_id in expanded_ids:
                item = self._item_by_id.get(object_id)
                if item is not None:
                    item.setExpanded(True)
        self._filter(self.search.text())

    def _object_icon(self, obj) -> QIcon:
        """Return an icon based on the object's components."""
        comp_types = [c.type.lower() for c in obj.components]
        if "spritecomponent" in comp_types:
            return icon("camera")
        if "rigidbody2d" in comp_types:
            return icon("grid")
        if "scriptcomponent" in comp_types:
            return icon("info")
        if "particlesystem" in comp_types:
            return icon("warning")
        return icon("component")

    def _add_item(self, obj, parent_item=None) -> QTreeWidgetItem:
        item = QTreeWidgetItem([obj.name])
        item.setData(0, Qt.ItemDataRole.UserRole, obj.id)
        self._item_by_id[obj.id] = item

        item.setIcon(0, self._object_icon(obj) if obj.active else icon("folder"))

        # Color inactive objects differently
        if not obj.active:
            item.setForeground(0, QColor(COLORS["muted"]))

        target = parent_item if parent_item is not None else self.tree
        if parent_item is None:
            self.tree.addTopLevelItem(item)
        else:
            parent_item.addChild(item)
        for child in self.scene.children(obj.id):
            self._add_item(child, item)
        return item

    def _refresh_colors(self) -> None:
        """Update item colors based on active state."""
        for obj_id, item in self._item_by_id.items():
            obj = self.scene.get_object(obj_id) if self.scene else None
            if obj is None:
                continue
            if obj.active:
                item.setForeground(0, QColor(COLORS["text"]))
                item.setIcon(0, self._object_icon(obj))
            else:
                item.setForeground(0, QColor(COLORS["muted"]))
                item.setIcon(0, icon("folder"))

    def _on_selection_changed(self) -> None:
        items = self.tree.selectedItems()
        object_ids = [
            item.data(0, Qt.ItemDataRole.UserRole)
            for item in items
            if item.data(0, Qt.ItemDataRole.UserRole) is not None
        ]
        self.selection_changed.emit(object_ids)

    def _on_item_double_clicked(self, item, column) -> None:
        object_id = item.data(0, Qt.ItemDataRole.UserRole)
        if object_id is None:
            return
        self._rename_selected(object_id)

    def _on_context_menu(self, position) -> None:
        item = self.tree.itemAt(position)
        menu = QMenu(self)
        create_action = QAction("Create Object", self)
        create_action.triggered.connect(self.create_object)
        menu.addAction(create_action)
        menu.addAction("Expand All", self.tree.expandAll)
        menu.addAction("Collapse All", self.tree.collapseAll)
        if item is not None:
            object_id = item.data(0, Qt.ItemDataRole.UserRole)
            menu.addSeparator()
            menu.addAction("Rename", lambda: self._rename_selected(object_id))
            menu.addAction("Duplicate", lambda: self.main_window.duplicate_object(object_id))
            menu.addAction("Create Child", lambda: self.main_window.create_object(parent_id=object_id))
            obj = self.scene.get_object(object_id) if self.scene else None
            if obj is not None:
                active_action = QAction("Active", self)
                active_action.setCheckable(True)
                active_action.setChecked(obj.active)
                active_action.toggled.connect(
                    lambda checked: self.main_window.set_property_undo(
                        object_id, "active", obj.active, checked
                    )
                )
                menu.addAction(active_action)
            menu.addAction("Delete", lambda: self._delete_selected(object_id))
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def create_object(self) -> None:
        if self.scene is None:
            return
        self.main_window.create_object()

    def delete_object(self) -> None:
        items = self.tree.selectedItems()
        if items:
            self.main_window.delete_object(items[0].data(0, Qt.ItemDataRole.UserRole))

    def _rename_selected(self, object_id: str) -> None:
        obj = self.scene.get_object(object_id) if self.scene else None
        if obj is None:
            return
        name, accepted = QInputDialog.getText(
            self,
            "Rename object",
            "Object name:",
            text=obj.name,
        )
        if accepted and name.strip() and name.strip() != obj.name:
            self.main_window.rename_object(object_id, name)

    def _delete_selected(self, object_id: str) -> None:
        self.main_window.delete_object(object_id)

    def select_object(self, object_id: str | None) -> None:
        self.select_objects([object_id] if object_id is not None else [])

    def selected_object_ids(self) -> list[str]:
        return [
            item.data(0, Qt.ItemDataRole.UserRole)
            for item in self.tree.selectedItems()
            if item.data(0, Qt.ItemDataRole.UserRole) is not None
        ]

    def select_objects(self, object_ids: list[str]) -> None:
        self.tree.blockSignals(True)
        self.tree.clearSelection()
        for object_id in object_ids:
            if object_id in self._item_by_id:
                item = self._item_by_id[object_id]
                item.setSelected(True)
                self.tree.setCurrentItem(item)
        self.tree.blockSignals(False)
