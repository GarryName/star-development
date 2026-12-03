from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from star_studio.services.scene_service import SceneModel
from star_studio.icons import icon
from star_studio.theme import COLORS

SECTION_BG = COLORS["panel_header"]
SECTION_BORDER = COLORS["border"]
ACCENT_BAR = COLORS["accent_strong"]
ACCENT = COLORS["accent"]
TEXT = COLORS["text"]
SECONDARY = COLORS["muted"]
MUTED = COLORS["muted"]
INPUT = COLORS["panel"]
BORDER = COLORS["border"]


class InspectorPanel(QWidget):
    """Editable inspector for the currently selected scene object."""

    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self.main_window = main_window
        self.scene: SceneModel | None = None
        self._object_id: str | None = None
        self._object_ids: list[str] = []
        self._fields: dict[str, object] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.container = QWidget()
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(6)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        self.empty_label = QLabel("No object selected.")
        self.empty_label.setObjectName("InspectorEmptyLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.container_layout.addWidget(self.empty_label)
        self.container_layout.addStretch()

    def set_scene(self, scene: SceneModel | None) -> None:
        self.scene = scene
        self._refresh()

    def set_selected(self, object_id: str | None) -> None:
        self.set_selected_many([object_id] if object_id is not None else [])

    def set_selected_many(self, object_ids: list[str]) -> None:
        self._object_ids = [
            object_id
            for object_id in dict.fromkeys(object_ids)
            if self.scene is not None and self.scene.get_object(object_id) is not None
        ]
        self._object_id = self._object_ids[0] if self._object_ids else None
        self._refresh()

    def _refresh(self) -> None:
        # Clear all widgets except stretch
        while self.container_layout.count() > 1:
            child = self.container_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        self._fields.clear()

        self.empty_label = QLabel("No object selected.")
        self.empty_label.setObjectName("InspectorEmptyLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.container_layout.addWidget(self.empty_label)

        if self.scene is None or self._object_id is None:
            return
        obj = self.scene.get_object(self._object_id)
        if obj is None:
            return
        self.empty_label.deleteLater()
        self.empty_label = None

        if len(self._object_ids) > 1:
            summary = QLabel(f"{len(self._object_ids)} objects selected")
            summary.setStyleSheet(f"color: {ACCENT}; font-weight: 600; padding: 8px 12px;")
            self.container_layout.addWidget(summary)

        # ---- Object section (borderless collapsible header)
        self._add_section_header("Object", self.container_layout)
        self._add_object_fields(obj)

        # ---- Transform section
        self._add_section_header("Transform", self.container_layout)
        self._add_transform_fields(obj)

        # ---- Components section
        self._add_section_header("Components", self.container_layout)
        if len(self._object_ids) == 1:
            self._add_components_group(obj)
        else:
            hint = QLabel("Select one object to edit its components.")
            hint.setStyleSheet(f"color: {MUTED}; padding: 5px 12px;")
            self.container_layout.addWidget(hint)

        self.container_layout.addStretch()

    def _add_section_header(self, title: str, parent_layout: QVBoxLayout) -> None:
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(6, 3, 6, 3)

        accent_bar = QFrame()
        accent_bar.setFixedSize(3, 18)
        accent_bar.setStyleSheet(f"background-color: {ACCENT_BAR}; border-radius: 1px;")
        header_layout.addWidget(accent_bar)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {ACCENT}; font-weight: 600; font-size: 12px; letter-spacing: 0.5px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        header.setStyleSheet(f"""
            QWidget {{
                background-color: {SECTION_BG};
                border-bottom: 1px solid {SECTION_BORDER};
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }}
        """)
        parent_layout.addWidget(header)

    def _add_property_row(self, parent_layout: QVBoxLayout, label_text: str, widget) -> None:
        row = QHBoxLayout()
        row.setContentsMargins(12, 4, 12, 4)
        row.setSpacing(8)

        label = QLabel(label_text)
        label.setStyleSheet(f"color: {SECONDARY}; font-size: 12px;")
        label.setFixedWidth(80)
        row.addWidget(label)

        row.addWidget(widget)
        row.addStretch()

        container = QWidget()
        container.setLayout(row)
        container.setStyleSheet(f"""
            QWidget {{
                background-color: {INPUT};
                border-bottom: 1px solid {BORDER};
            }}
        """)
        parent_layout.addWidget(container)

    def _add_object_fields(self, obj) -> None:
        # Name
        name_edit = QLineEdit(obj.name)
        if len(self._object_ids) > 1:
            name_edit.setText("Multiple objects")
            name_edit.setEnabled(False)
        else:
            name_edit.editingFinished.connect(lambda: self._apply_name(name_edit.text()))
        self._add_property_row(self.container_layout, "Name", name_edit)
        self._fields["name"] = name_edit

        tags_edit = QLineEdit(", ".join(obj.tags))
        tags_edit.setPlaceholderText("Comma-separated labels")
        tags_edit.setToolTip("Labels help organize and find objects in the Scene Tree.")
        tags_edit.editingFinished.connect(
            lambda: self._apply_property_undo(
                "tags",
                [tag.strip() for tag in tags_edit.text().split(",") if tag.strip()],
            )
        )
        self._add_property_row(self.container_layout, "Tags", tags_edit)
        self._fields["tags"] = tags_edit

        # Active
        active = QCheckBox()
        active.setChecked(obj.active)
        active.stateChanged.connect(lambda state: self._apply_property_undo("active", bool(state)))
        active.setStyleSheet(f"QCheckBox::indicator {{ width: 16px; height: 16px; }}")
        self._add_property_row(self.container_layout, "Active", active)
        self._fields["active"] = active

        # Layer
        layer = QComboBox()
        if self.scene:
            for identifier in self.scene.layers:
                layer.addItem(identifier)
        layer.setCurrentText(obj.layer)
        layer.currentTextChanged.connect(lambda value: self._apply_property_undo("layer", str(value)))
        self._add_property_row(self.container_layout, "Layer", layer)
        self._fields["layer"] = layer

        # Draw Priority
        draw_priority = QSpinBox()
        draw_priority.setRange(-9999, 9999)
        draw_priority.setValue(obj.draw_priority)
        draw_priority.editingFinished.connect(lambda: self._apply_property_undo("draw_priority", draw_priority.value()))
        self._add_property_row(self.container_layout, "Draw Priority", draw_priority)
        self._fields["draw_priority"] = draw_priority

    def _add_transform_fields(self, obj) -> None:
        # Position X/Y with color-coded inputs
        pos_widget = QWidget()
        pos_layout = QHBoxLayout(pos_widget)
        pos_layout.setContentsMargins(0, 0, 0, 0)
        pos_layout.setSpacing(6)

        position_x = QDoubleSpinBox()
        position_x.setRange(-99999.0, 99999.0)
        position_x.setDecimals(2)
        position_x.setValue(float(obj.transform.position[0]))
        position_x.setStyleSheet(f"""
            QDoubleSpinBox {{
                background-color: {COLORS["input"]};
                border: none;
                border-left: 2px solid {COLORS["accent_strong"]};
                border-radius: 2px;
                padding: 2px 6px;
                color: {TEXT};
            }}
        """)
        position_x.editingFinished.connect(lambda: self._apply_vector("position", position_x, position_y))

        position_y = QDoubleSpinBox()
        position_y.setRange(-99999.0, 99999.0)
        position_y.setDecimals(2)
        position_y.setValue(float(obj.transform.position[1]))
        position_y.setStyleSheet(f"""
            QDoubleSpinBox {{
                background-color: {COLORS["input"]};
                border: none;
                border-left: 2px solid {COLORS["blue"]};
                border-radius: 2px;
                padding: 2px 6px;
                color: {TEXT};
            }}
        """)
        position_y.editingFinished.connect(lambda: self._apply_vector("position", position_x, position_y))

        pos_layout.addWidget(QLabel("Position"))
        pos_layout.addWidget(position_x)
        pos_layout.addWidget(position_y)
        pos_layout.addStretch()

        self.container_layout.addWidget(pos_widget)
        self._fields["position_x"] = position_x
        self._fields["position_y"] = position_y

        # Rotation
        rotation = QDoubleSpinBox()
        rotation.setRange(-99999.0, 99999.0)
        rotation.setDecimals(2)
        rotation.setValue(float(obj.transform.rotation))
        rotation.editingFinished.connect(lambda: self._apply_float_undo(rotation.value()))
        self._add_property_row(self.container_layout, "Rotation", rotation)
        self._fields["rotation"] = rotation

        # Scale X/Y with color-coded inputs
        scale_widget = QWidget()
        scale_layout = QHBoxLayout(scale_widget)
        scale_layout.setContentsMargins(0, 0, 0, 0)
        scale_layout.setSpacing(6)

        scale_x = QDoubleSpinBox()
        scale_x.setRange(-99999.0, 99999.0)
        scale_x.setDecimals(2)
        scale_x.setValue(float(obj.transform.scale[0]))
        scale_x.setStyleSheet(f"""
            QDoubleSpinBox {{
                background-color: {COLORS["input"]};
                border: none;
                border-left: 2px solid {COLORS["accent_strong"]};
                border-radius: 2px;
                padding: 2px 6px;
                color: {TEXT};
            }}
        """)
        scale_x.editingFinished.connect(lambda: self._apply_vector("scale", scale_x, scale_y))

        scale_y = QDoubleSpinBox()
        scale_y.setRange(-99999.0, 99999.0)
        scale_y.setDecimals(2)
        scale_y.setValue(float(obj.transform.scale[1]))
        scale_y.setStyleSheet(f"""
            QDoubleSpinBox {{
                background-color: {COLORS["input"]};
                border: none;
                border-left: 2px solid {COLORS["blue"]};
                border-radius: 2px;
                padding: 2px 6px;
                color: {TEXT};
            }}
        """)
        scale_y.editingFinished.connect(lambda: self._apply_vector("scale", scale_x, scale_y))

        scale_layout.addWidget(QLabel("Scale"))
        scale_layout.addWidget(scale_x)
        scale_layout.addWidget(scale_y)
        scale_layout.addStretch()

        self.container_layout.addWidget(scale_widget)
        self._fields["scale_x"] = scale_x
        self._fields["scale_y"] = scale_y

    def _add_components_group(self, obj) -> None:
        if not obj.components:
            empty = QLabel("No components yet.")
            empty.setStyleSheet(f"color: {MUTED}; padding: 5px 12px;")
            self.container_layout.addWidget(empty)
        for index, component in enumerate(obj.components):
            row = QHBoxLayout()
            row.setContentsMargins(12, 4, 12, 4)
            row.setSpacing(8)

            type_icon = QLabel()
            type_icon.setPixmap(icon("component").pixmap(16, 16))
            row.addWidget(type_icon)

            type_label = QLabel(component.type)
            type_label.setStyleSheet(f"color: {TEXT}; font-size: 12px;")
            row.addWidget(type_label)

            row.addStretch()

            remove = QPushButton("Remove")
            remove.setFixedSize(70, 26)
            remove.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    color: {MUTED};
                    border: none;
                    border-radius: 2px;
                    font-size: 11px;
                }}
                QPushButton:hover {{
                    background-color: rgba(239, 68, 68, 0.15);
                    color: {COLORS["error"]};
                }}
            """)
            remove.clicked.connect(lambda checked=False, index=index: self.main_window.remove_component(self._object_id, index))
            row.addWidget(remove)

            container = QWidget()
            container.setLayout(row)
            container.setStyleSheet(f"""
                QWidget {{
                    background-color: {INPUT};
                    border-bottom: 1px solid {BORDER};
                }}
            """)
            self.container_layout.addWidget(container)
            if component.type == "TileMapComponent":
                self._add_tilemap_fields(index, component.properties)

        # Low-profile + Add Component button at bottom
        add_btn = QPushButton("+ Add Component")
        add_btn.setFixedHeight(26)
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {ACCENT};
                border: 1px solid {ACCENT};
                border-radius: 2px;
                font-size: 11px;
                font-weight: 500;
                padding: 2px 12px;
            }}
            QPushButton:hover {{
                background-color: {ACCENT};
                color: {TEXT};
            }}
        """)
        add_btn.clicked.connect(self._prompt_add_component)

        add_container = QWidget()
        add_layout = QHBoxLayout(add_container)
        add_layout.setContentsMargins(12, 6, 12, 6)
        add_layout.addStretch()
        add_layout.addWidget(add_btn)
        add_layout.addStretch()
        self.container_layout.addWidget(add_container)

    def _prompt_add_component(self) -> None:
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getItem(
            self,
            "Add Component",
            "Choose component:",
            ["TileMapComponent", "SpriteComponent", "ScriptComponent"],
            editable=True,
        )
        if ok and text:
            self.main_window.add_component(self._object_id, text.strip())

    def _add_tilemap_fields(self, index: int, properties: dict) -> None:
        path_edit = QLineEdit(str(properties.get("tileset_path", "")))
        path_edit.setPlaceholderText("Tileset image path (inside assets/)")
        path_edit.editingFinished.connect(
            lambda: self._set_component_property(
                index, "tileset_path", path_edit.text().strip()
            )
        )
        self._add_property_row(self.container_layout, "Tileset", path_edit)

        dimensions = QWidget()
        dimensions_layout = QHBoxLayout(dimensions)
        dimensions_layout.setContentsMargins(12, 4, 12, 4)
        dimensions_layout.addWidget(QLabel("Tile size"))
        for key in ("tile_width", "tile_height"):
            field = QSpinBox()
            field.setRange(1, 4096)
            field.setValue(int(properties.get(key, 16)))
            field.setToolTip(key.replace("_", " ").title())
            field.valueChanged.connect(
                lambda value, property_name=key: self._set_component_property(
                    index, property_name, value
                )
            )
            dimensions_layout.addWidget(field)
        dimensions_layout.addStretch()
        self.container_layout.addWidget(dimensions)

        cells = properties.get("tiles", {})
        cell_text = "; ".join(
            f"{cell}={tile}" for cell, tile in sorted(cells.items())
        ) if isinstance(cells, dict) else ""
        cells_edit = QLineEdit(cell_text)
        cells_edit.setPlaceholderText("Cells: 0,0=0; 1,0=2")
        cells_edit.setToolTip("Cell coordinates and zero-based tile IDs from the atlas.")
        cells_edit.editingFinished.connect(
            lambda: self._apply_tilemap_cells(index, cells_edit)
        )
        self._add_property_row(self.container_layout, "Tile cells", cells_edit)

    def _set_component_property(self, index: int, key: str, value: object) -> None:
        if self._object_id is not None:
            self.main_window.set_component_property_undo(
                self._object_id, index, key, value
            )

    def _apply_tilemap_cells(self, index: int, edit: QLineEdit) -> None:
        cells: dict[str, int] = {}
        try:
            for entry in edit.text().split(";"):
                entry = entry.strip()
                if not entry:
                    continue
                cell, raw_tile_id = entry.split("=", 1)
                column, row = (int(value.strip()) for value in cell.split(",", 1))
                tile_id = int(raw_tile_id.strip())
                if tile_id < 0:
                    raise ValueError("Tile IDs must be zero or greater.")
                cells[f"{column},{row}"] = tile_id
        except ValueError as exc:
            self.main_window.statusBar().showMessage(
                f"Invalid tile cells: {exc}", 5000
            )
            return
        self._set_component_property(index, "tiles", cells)

    # ------------------------------------------------------------------ property application
    def _apply_property_undo(self, field: str, value: object) -> None:
        if self.scene is None or self._object_id is None:
            return
        if len(self._object_ids) > 1:
            self.main_window.set_property_for_objects(self._object_ids, field, value)
            return
        self.main_window.set_property_undo(self._object_id, field, None, value)

    def _apply_float_undo(self, value: float) -> None:
        if self.scene is None or self._object_id is None:
            return
        if len(self._object_ids) > 1:
            self.main_window.set_transform_for_objects(self._object_ids, "rotation", value)
            return
        obj = self.scene.get_object(self._object_id)
        if obj is not None:
            self.main_window.set_rotation_undo(self._object_id, obj.transform.rotation, value)

    def _apply_name(self, text: str) -> None:
        if self.scene is not None and self._object_id is not None:
            self.main_window.rename_object(self._object_id, text)

    def _apply_vector(self, field: str, x_edit: QDoubleSpinBox, y_edit: QDoubleSpinBox) -> None:
        if self.scene is None or self._object_id is None:
            return
        try:
            x = float(x_edit.value())
            y = float(y_edit.value())
        except ValueError:
            return
        if len(self._object_ids) > 1:
            self.main_window.set_transform_for_objects(self._object_ids, field, [x, y])
        elif field == "position":
            obj = self.scene.get_object(self._object_id)
            if obj is not None:
                old = list(obj.transform.position)
                self.main_window.set_transform_position(self._object_id, old, [x, y])
        elif field == "scale":
            obj = self.scene.get_object(self._object_id)
            if obj is not None:
                old = list(obj.transform.scale)
                self.main_window.set_transform_scale(self._object_id, old, [x, y])

    def _apply_component_properties(self, index: int, text: str) -> None:
        if self.scene is None or self._object_id is None:
            return
        self.scene.set_component_property(self._object_id, index, "raw", text)