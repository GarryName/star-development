from __future__ import annotations

import time
import traceback
from typing import Callable

from PySide6.QtCore import QObject, QTimer, Signal

from star_engine.graphics.camera import Camera2D
from star_engine.performance.profiler import EngineProfiler
from star_engine.project import GameProject
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.game_object import GameObject
from star_engine.scene.scene import Scene
from star_engine.scene.transform import Vector2
from star_engine.graphics.sprite import SpriteComponent
from star_engine.graphics.tilemap import TileMapComponent
from star_engine.scene.component import Component
from star_studio.services.scene_service import SceneModel


class RuntimeService(QObject):
    """Runs a headless copy of the project scene in-process.

    Editor state (the :class:`SceneModel`) and runtime state (the simulated
    engine scene) are kept separate. Play/pause/resume/stop/restart are driven
    from the editor without affecting the authored scene model. The update loop
    is driven by a QTimer in the GUI thread so shutdown is clean and there is
    no separate worker thread to tear down.
    """

    error_occurred = Signal(str)
    state_changed = Signal(str)
    profiler_updated = Signal(object)

    def __init__(self, project: GameProject) -> None:
        super().__init__()
        self.project = project
        self._timer: QTimer | None = None
        self._paused = False
        self._scene: Scene | None = None
        self._camera: Camera2D | None = None
        self._surface = None
        self._renderer = None
        self._profiler = EngineProfiler(enabled=True)
        self._clock = None
        self.errors: list[str] = []
        self.project_asset_manager = AssetManager(project.root)
        self._target_fps = project.settings.target_fps if project else 60
        self._previous_time = time.perf_counter()

    # ------------------------------------------------------------------ control
    def start(self) -> "RuntimeService":
        if self._timer is not None:
            return self
        self._paused = False
        self.errors.clear()
        self._profiler.reset()
        self._profiler.start_tracing()
        self._previous_time = time.perf_counter()
        self._scene = self._build_runtime_scene(self.project)
        self._camera = self._scene.camera if self._scene is not None else None
        self._timer = QTimer(self)
        self._timer.setObjectName("star-studio-runtime")
        self._timer.timeout.connect(self._tick)
        interval = max(1, int(1000.0 / max(1.0, float(self._target_fps))))
        self._timer.start(interval)
        self.state_changed.emit("playing")
        return self

    def pause(self) -> None:
        self._paused = True
        self.state_changed.emit("paused")

    def resume(self) -> None:
        self._paused = False
        self.state_changed.emit("playing")

    def stop(self) -> None:
        if self._timer is not None:
            self._timer.stop()
            self._timer.timeout.disconnect(self._tick)
            self._timer.deleteLater()
            self._timer = None
        if self._scene is not None:
            try:
                self._scene._unload()
            except Exception:
                pass
        self._scene = None
        self._camera = None
        self._surface = None
        self._renderer = None
        self._profiler.stop_tracing()
        self.state_changed.emit("stopped")

    def restart(self) -> None:
        self.stop()
        self.start()

    @property
    def running(self) -> bool:
        return self._timer is not None and self._timer.isActive()

    @property
    def paused(self) -> bool:
        return self._paused

    @property
    def profiler(self) -> EngineProfiler:
        return self._profiler

    # ------------------------------------------------------------------ runtime snapshot
    def _build_runtime_scene(self, project: GameProject) -> Scene:
        import pygame

        pygame.display.init()
        pygame.display.set_mode((1, 1), pygame.HIDDEN)

        runtime_scene = Scene(project.settings.entry_scene)
        try:
            scene_model = SceneModel.load(project, project.settings.entry_scene)
        except Exception:
            return runtime_scene

        # Build runtime game objects from the editable scene model.
        for obj in scene_model.root_objects():
            self._build_object(runtime_scene, scene_model, obj, None)
        runtime_scene._load()
        return runtime_scene

    def _build_object(
        self,
        scene: Scene,
        scene_model: SceneModel,
        model_obj,
        parent: GameObject | None,
    ) -> GameObject:
        game_object = scene.create_object(
            model_obj.name,
            active=model_obj.active,
            parent=parent,
            layer=model_obj.layer,
            draw_priority=model_obj.draw_priority,
        )
        game_object.transform.position = Vector2(
            float(model_obj.transform.position[0]),
            float(model_obj.transform.position[1]),
        )
        game_object.transform.rotation = model_obj.transform.rotation
        game_object.transform.scale = Vector2(
            float(model_obj.transform.scale[0]),
            float(model_obj.transform.scale[1]),
        )
        for component in model_obj.components:
            self._attach_component(game_object, component)
        for child in scene_model.children(model_obj.id):
            self._build_object(scene, scene_model, child, game_object)
        return game_object

    def _attach_component(self, game_object: GameObject, component) -> None:
        type_name = component.type
        properties = component.properties
        if type_name == "SpriteComponent":
            image_path = properties.get("image_path")
            if not image_path:
                return
            try:
                game_object.add_component(
                    SpriteComponent(
                        self.project_asset_manager,
                        str(image_path),
                        visible=bool(properties.get("visible", True)),
                        flip_x=bool(properties.get("flip_x", False)),
                        flip_y=bool(properties.get("flip_y", False)),
                        alpha=int(properties.get("alpha", 255)),
                        scale=(
                            float(properties.get("scale_x", 1.0)),
                            float(properties.get("scale_y", 1.0)),
                        ),
                        opacity=float(properties.get("opacity", 1.0)),
                    )
                )
            except Exception as exc:
                self.errors.append(str(exc))
                self.error_occurred.emit(str(exc))
        elif type_name == "TileMapComponent":
            tileset_path = properties.get("tileset_path")
            if not tileset_path:
                return
            try:
                raw_tiles = properties.get("tiles", {})
                tiles = {
                    tuple(int(part) for part in cell.split(",")): int(tile_id)
                    for cell, tile_id in raw_tiles.items()
                }
                game_object.add_component(
                    TileMapComponent(
                        self.project_asset_manager,
                        str(tileset_path),
                        tile_size=(
                            int(properties.get("tile_width", 16)),
                            int(properties.get("tile_height", 16)),
                        ),
                        tiles=tiles,
                    )
                )
            except Exception as exc:
                self.errors.append(str(exc))
                self.error_occurred.emit(str(exc))

    # ------------------------------------------------------------------ loop
    def _tick(self) -> None:
        if self._paused or self._scene is None:
            return
        now = time.perf_counter()
        delta_time = now - self._previous_time
        self._previous_time = now
        try:
            self._profiler.begin_frame()
            self._scene.update(delta_time)
            self._profiler.end_frame()
        except Exception as exc:
            self.errors.append(traceback.format_exc())
            self.error_occurred.emit(str(exc))
            self.stop()
            return
        self.profiler_updated.emit(self._profiler)
