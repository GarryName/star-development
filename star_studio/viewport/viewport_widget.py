from __future__ import annotations

import math

from PySide6.QtCore import Qt, QPoint, QPointF, QRect, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from star_engine.graphics.camera import Camera2D
from star_engine.scene.transform import Vector2
from star_studio.services.scene_service import SceneModel
from star_studio.viewport.render_target import RenderTarget
from star_studio.theme import COLORS

GIZMO_NONE = "none"
GIZMO_MOVE = "move"
GIZMO_ROTATE = "rotate"
GIZMO_SCALE = "scale"


class ViewportWidget(QWidget):
    """2D scene preview.

    Renders the live project scene model through an off-screen Pygame render
    target (no SDL window) and supports object selection, camera pan/zoom and
    move/rotate/scale gizmos that mutate the scene model directly.
    """

    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self.main_window = main_window
        self.project = None
        self.scene: SceneModel | None = None
        self._render_target: RenderTarget | None = None
        self._camera = Camera2D(viewport=(0, 0, 800, 600))
        self._image: QImage | None = None
        self.setMinimumHeight(300)
        self.setMouseTracking(True)
        self._selected_id: str | None = None
        self._gizmo_mode = GIZMO_NONE
        self._gizmo_axis: str | None = None
        self._gizmo_drag = False
        self._gizmo_start_pos = QPointF()
        self._gizmo_start_world = Vector2()
        self._gizmo_start_rotation = 0.0
        self._gizmo_start_scale = Vector2(1.0, 1.0)
        self._gizmo_start_position = Vector2()
        self.snap_enabled = False
        self.snap_step = 10.0
        self.grid_visible = True
        self.camera_guide: tuple[int, int] | None = None

    def load_project(self, project) -> None:
        self.project = project
        self.scene = None
        self._selected_id = None
        if project is not None:
            size = (max(1, self.width()), max(1, self.height())) or (800, 600)
            self._render_target = RenderTarget(project.root, size=size)
            self._camera = Camera2D(viewport=(0, 0, size[0], size[1]))
            self._load_scene(project.settings.entry_scene)
        self.update()

    def _load_scene(self, name: str) -> None:
        if self.project is None or self._render_target is None:
            return
        try:
            self.scene = SceneModel.load(self.project, name)
        except Exception:
            self.scene = SceneModel(name)
        self._selected_id = None
        self.update()

    def scene_model(self) -> SceneModel | None:
        return self.scene

    def set_camera_position(self, x: float, y: float) -> None:
        self._camera.position = Vector2(x, y)
        self.update()

    def move_camera(self, dx: float, dy: float) -> None:
        self._camera.move((dx, dy))
        self.update()

    def set_camera_zoom(self, zoom: float) -> None:
        self._camera.zoom = max(0.1, min(10.0, float(zoom)))
        self.update()

    def reset_camera(self) -> None:
        self._camera.position = Vector2(0, 0)
        self._camera.zoom = 1.0
        self.update()

    def frame_selected(self) -> None:
        obj = self.selected_object()
        if obj is None:
            return
        position, _, _ = self._object_world_transform(obj)
        self._camera.position = Vector2(position.x, position.y)
        self._camera.zoom = 1.5
        self.update()

    def frame_all(self) -> None:
        if self.scene is None or not self.scene.objects:
            self.reset_camera()
            return
        positions = [
            self._object_world_transform(obj)[0]
            for obj in self.scene.objects.values()
            if obj.active
        ]
        if not positions:
            self.reset_camera()
            return
        min_x = min(point.x for point in positions)
        max_x = max(point.x for point in positions)
        min_y = min(point.y for point in positions)
        max_y = max(point.y for point in positions)
        width = max(max_x - min_x, 48.0)
        height = max(max_y - min_y, 48.0)
        view_width = max(1, self.width() - 80)
        view_height = max(1, self.height() - 80)
        self._camera.position = Vector2((min_x + max_x) / 2, (min_y + max_y) / 2)
        self._camera.zoom = max(0.1, min(10.0, min(view_width / width, view_height / height)))
        self.update()

    def toggle_grid(self) -> bool:
        self.grid_visible = not self.grid_visible
        self.update()
        return self.grid_visible

    def set_camera_guide(self, size: tuple[int, int] | None) -> None:
        if size is not None and (
            len(size) != 2 or not all(isinstance(value, int) and value > 0 for value in size)
        ):
            raise ValueError("Camera guide size must contain two positive integers.")
        self.camera_guide = size
        self.update()

    def zoom_camera(self, factor: float, center: QPoint | None = None) -> None:
        if center is None:
            center = QPoint(self.width() // 2, self.height() // 2)
        world_before = self._camera.screen_to_world(Vector2(center.x(), center.y()))
        self._camera.zoom = max(0.1, min(10.0, self._camera.zoom * factor))
        world_after = self._camera.screen_to_world(Vector2(center.x(), center.y()))
        self._camera.position = Vector2(
            self._camera.position.x + (world_before.x - world_after.x),
            self._camera.position.y + (world_before.y - world_after.y),
        )
        self.update()

    def selected_id(self) -> str | None:
        return self._selected_id

    def select(self, object_id: str | None) -> None:
        self._selected_id = object_id
        self.selection_changed.emit(object_id)
        self.update()

    def selected_object(self):
        if self.scene is None or self._selected_id is None:
            return None
        return self.scene.get_object(self._selected_id)

    def set_gizmo_mode(self, mode: str) -> None:
        self._gizmo_mode = mode
        self._gizmo_axis = None
        self._gizmo_drag = False
        self.update()

    def gizmo_mode(self) -> str:
        return self._gizmo_mode
    def resizeEvent(self, event) -> None:
        size = (max(1, self.width()), max(1, self.height()))
        if self._render_target is not None:
            self._render_target.resize(size[0], size[1])
        self._camera.viewport = (0, 0, size[0], size[1])
        self._image = None
        self.update()
        super().resizeEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(COLORS["window"]))
        if self._render_target is not None and self.scene is not None:
            surface = self._render_target.render_image(
                self.scene,
                self._camera,
                self._selected_id,
                grid_visible=self.grid_visible,
            )
            self._image = self._render_target.to_qimage(surface)
            if self._image is not None and not self._image.isNull():
                painter.drawImage(QPointF(0, 0), self._image)
            self._draw_camera_frame(painter)
        else:
            self._draw_empty_state(painter)
        self._draw_gizmos(painter)
        self._draw_hud(painter)
        painter.end()

    def _draw_empty_state(self, painter: QPainter) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor(COLORS["muted"]), 2)
        painter.setPen(pen)
        font = painter.font()
        font.setPointSize(14)
        painter.setFont(font)
        text = "No scene loaded — open or create a project to start"
        rect = self.rect()
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_camera_frame(self, painter: QPainter) -> None:
        """Draw the selected output aspect ratio as an editor-only overlay."""
        if self._render_target is None:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor(COLORS["muted"]), 1)
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if self.camera_guide is None:
            painter.drawRect(self.rect().adjusted(4, 4, -4, -4))
            return

        guide_width, guide_height = self.camera_guide
        scale = min(self.width() / guide_width, self.height() / guide_height)
        frame_width = guide_width * scale
        frame_height = guide_height * scale
        left = (self.width() - frame_width) / 2
        top = (self.height() - frame_height) / 2
        frame = QRectF(left, top, frame_width, frame_height)
        shade = QColor(0, 0, 0, 85)
        painter.fillRect(QRectF(0, 0, self.width(), top), shade)
        painter.fillRect(QRectF(0, top, left, frame_height), shade)
        painter.fillRect(QRectF(frame.right(), top, self.width() - frame.right(), frame_height), shade)
        painter.fillRect(QRectF(0, frame.bottom(), self.width(), self.height() - frame.bottom()), shade)
        painter.drawRect(frame)
        painter.setPen(QColor(COLORS["text"]))
        painter.drawText(
            frame.adjusted(6, 4, -6, -4),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
            f"{guide_width} x {guide_height}",
        )

    def _draw_hud(self, painter: QPainter) -> None:
        """Draw floating HUD overlay in top-left corner."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        font = painter.font()
        font.setPointSize(10)
        painter.setFont(font)

        zoom = int(self._camera.zoom * 100)
        # Determine grid size based on zoom
        if self._camera.zoom > 2.0:
            grid_size = 10
        elif self._camera.zoom > 1.0:
            grid_size = 25
        else:
            grid_size = 50

        text = f"2D  |  Zoom: {zoom}%  |  Grid: {grid_size}px"

        # Background panel
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(text)
        text_height = metrics.height()
        pad = 8
        panel_x = 10
        panel_y = 10
        panel_w = text_width + 2 * pad
        panel_h = text_height + 2 * pad

        # Semi-transparent dark background
        painter.fillRect(panel_x, panel_y, panel_w, panel_h, QColor(0, 0, 0, 120))

        # Accent left bar
        painter.fillRect(panel_x, panel_y, 3, panel_h, QColor(COLORS["accent_strong"]))

        # Text
        painter.setPen(QColor(COLORS["text"]))
        painter.drawText(panel_x + pad, panel_y + pad + text_height - 2, text)


    def mousePressEvent(self, event) -> None:
        if self.scene is None:
            return
        if event.button() == Qt.LeftButton:
            world = self._screen_to_world(event.position())
            hit = self._pick_object(world)
            if hit is not None:
                self.select(hit)
                self._start_gizmo(event.position(), world)
            else:
                self.select(None)
                self._start_pan(event.position())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._gizmo_drag and self._selected_id is not None:
            self._update_gizmo(event.position())
            self.update()
            return
        if getattr(self, "_pan_start", None) is not None:
            delta = event.position() - self._pan_start
            self._pan_start = event.position()
            self.move_camera(-delta.x(), -delta.y())
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            if self._gizmo_drag and self.scene is not None and self._selected_id is not None:
                obj = self.scene.get_object(self._selected_id)
                if obj is not None:
                    old_position = [self._gizmo_start_position.x, self._gizmo_start_position.y]
                    old_scale = [self._gizmo_start_scale.x, self._gizmo_start_scale.y]
                    if self._gizmo_mode == GIZMO_MOVE:
                        if list(obj.transform.position) != old_position:
                            self.main_window.set_transform_position(
                                self._selected_id, old_position, list(obj.transform.position)
                            )
                    elif self._gizmo_mode == GIZMO_ROTATE:
                        if obj.transform.rotation != self._gizmo_start_rotation:
                            self.main_window.set_rotation_undo(
                                self._selected_id, self._gizmo_start_rotation, obj.transform.rotation
                            )
                    elif self._gizmo_mode == GIZMO_SCALE:
                        if list(obj.transform.scale) != old_scale:
                            self.main_window.set_transform_scale(
                                self._selected_id, old_scale, list(obj.transform.scale)
                            )
            self._gizmo_drag = False
            self._gizmo_axis = None
            self._pan_start = None
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:
        factor = 1.1 if event.angleDelta().y() > 0 else 1 / 1.1
        self.zoom_camera(factor, event.position().toPoint())
        super().wheelEvent(event)

    def _screen_to_world(self, pos: QPointF) -> Vector2:
        return self._camera.screen_to_world(Vector2(pos.x(), pos.y()))

    def _pick_object(self, world: Vector2):
        if self.scene is None:
            return None
        picked = None
        for obj in self.scene.objects.values():
            if not obj.active:
                continue
            position, rotation, scale = self._object_world_transform(obj)
            half = Vector2(24 * abs(scale.x), 24 * abs(scale.y))
            rect = QRect(
                round(position.x - half.x),
                round(position.y - half.y),
                max(1, round(2 * half.x)),
                max(1, round(2 * half.y)),
            )
            if rect.contains(round(world.x), round(world.y)):
                picked = obj.id
        return picked

    def _object_world_transform(self, obj) -> tuple[Vector2, float, Vector2]:
        if self._render_target is not None:
            return self._render_target._world_transform(self.scene, obj)
        return (
            Vector2(float(obj.transform.position[0]), float(obj.transform.position[1])),
            float(obj.transform.rotation),
            Vector2(float(obj.transform.scale[0]), float(obj.transform.scale[1])),
        )

    def _start_gizmo(self, pos: QPointF, world: Vector2) -> None:
        self._gizmo_drag = False
        self._gizmo_start_pos = pos
        if self._selected_id is None or self._gizmo_mode == GIZMO_NONE:
            return
        obj = self.scene.get_object(self._selected_id)
        if obj is None:
            return
        axis = self._gizmo_hit_test(pos)
        if axis is None:
            self.select(self._selected_id)
            return
        self._gizmo_axis = axis
        self._gizmo_drag = True
        self._gizmo_start_world = Vector2(world.x, world.y)
        self._gizmo_start_position = Vector2(
            float(obj.transform.position[0]), float(obj.transform.position[1])
        )
        self._gizmo_start_rotation = float(obj.transform.rotation)
        self._gizmo_start_scale = Vector2(obj.transform.scale[0], obj.transform.scale[1])

    def _start_pan(self, pos: QPointF) -> None:
        self._pan_start = pos

    def _gizmo_hit_test(self, pos: QPointF) -> str | None:
        if self._gizmo_mode == GIZMO_NONE or self._selected_id is None:
            return None
        obj = self.scene.get_object(self._selected_id)
        if obj is None:
            return None
        position, rotation, scale = self._object_world_transform(obj)
        screen = self._camera.world_to_screen(position)
        dx = pos.x() - screen.x
        dy = pos.y() - screen.y
        if self._gizmo_mode == GIZMO_MOVE:
            if abs(dx) < 14 and abs(dy) < 6:
                return "x"
            if abs(dy) < 14 and abs(dx) < 6:
                return "y"
            if abs(dx) < 14 and abs(dy) < 14:
                return "all"
        if self._gizmo_mode == GIZMO_ROTATE:
            distance = math.hypot(dx, dy)
            if 18 < distance < 34:
                return "all"
        if self._gizmo_mode == GIZMO_SCALE:
            if abs(dx) < 10 and abs(dy) < 10:
                return "all"
        return None

    def _update_gizmo(self, pos: QPointF) -> None:
        if self.scene is None or self._selected_id is None or not self._gizmo_drag:
            return
        obj = self.scene.get_object(self._selected_id)
        if obj is None:
            return
        world = self._screen_to_world(pos)
        start_world = self._gizmo_start_world
        dx = world.x - start_world.x
        dy = world.y - start_world.y
        if self._gizmo_mode == GIZMO_MOVE:
            x = self._gizmo_start_position.x
            y = self._gizmo_start_position.y
            if self._gizmo_axis == "x":
                x += dx
            elif self._gizmo_axis == "y":
                y += dy
            elif self._gizmo_axis == "all":
                x += dx
                y += dy
            if self.snap_enabled:
                x = round(x / self.snap_step) * self.snap_step
                y = round(y / self.snap_step) * self.snap_step
            self.scene.set_position(self._selected_id, x, y)
        elif self._gizmo_mode == GIZMO_ROTATE:
            self.scene.set_rotation(
                self._selected_id,
                self._gizmo_start_rotation + dx * 0.5 + dy * 0.5,
            )
        elif self._gizmo_mode == GIZMO_SCALE:
            factor = 1.0 + (dx - dy) * 0.005
            factor = max(0.01, factor)
            self.scene.set_scale(
                self._selected_id,
                self._gizmo_start_scale.x * factor,
                self._gizmo_start_scale.y * factor,
            )

    def _draw_gizmos(self, painter: QPainter) -> None:
        if self.scene is None or self._selected_id is None or self._gizmo_mode == GIZMO_NONE:
            return
        obj = self.scene.get_object(self._selected_id)
        if obj is None or self._render_target is None:
            return
        position, rotation, scale = self._render_target._world_transform(self.scene, obj)
        screen = self._camera.world_to_screen(position)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._gizmo_mode == GIZMO_MOVE:
            length = 24
            for axis, (ex, ey), color in (
                ("x", (length, 0), COLORS["accent_strong"]),
                ("y", (0, -length), COLORS["blue"]),
                ("all", (0, 0), "#f1c40f"),
            ):
                painter.setPen(QPen(QColor(color), 3))
                painter.drawLine(int(screen.x), int(screen.y), int(screen.x + ex), int(screen.y + ey))
        elif self._gizmo_mode == GIZMO_ROTATE:
            painter.setPen(QPen(QColor("#9b59b6"), 2))
            painter.drawEllipse(QPointF(screen.x, screen.y), 26, 26)
        elif self._gizmo_mode == GIZMO_SCALE:
            painter.setPen(QPen(QColor("#e67e22"), 2))
            size = 10
            painter.drawRect(QRect(int(screen.x - size), int(screen.y - size), 2 * size, 2 * size))
    selection_changed = Signal(object)
