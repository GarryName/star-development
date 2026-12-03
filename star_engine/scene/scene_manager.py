from __future__ import annotations

from typing import TYPE_CHECKING

from star_engine.errors import EngineError
from star_engine.scene.scene import Scene

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer


class SceneManager:
    """Owns scenes and guarantees that at most one scene is active."""

    def __init__(self) -> None:
        self._scenes: dict[str, Scene] = {}
        self._active_scene: Scene | None = None
        self._transitioning = False

    @property
    def active_scene(self) -> Scene | None:
        return self._active_scene

    @property
    def scenes(self) -> tuple[Scene, ...]:
        return tuple(self._scenes.values())

    def create_scene(self, name: str) -> Scene:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Scene name must be a non-empty string")
        if name in self._scenes:
            raise EngineError(f"Scene {name!r} already exists")
        scene = Scene(name)
        scene._manager = self
        self._scenes[name] = scene
        return scene

    def add_scene(self, scene: Scene) -> None:
        if not isinstance(scene, Scene):
            raise TypeError("Expected a Scene")
        if scene._manager is not None:
            raise EngineError("Scene is already registered with a scene manager")
        if scene.name in self._scenes:
            raise EngineError(f"Scene {scene.name!r} already exists")
        scene._manager = self
        self._scenes[scene.name] = scene

    def get_scene(self, name: str) -> Scene | None:
        if not isinstance(name, str):
            raise TypeError("Scene lookup key must be a string")
        return self._scenes.get(name)

    def load_scene(self, scene: Scene | str) -> Scene:
        self._ensure_not_transitioning()
        target = self._resolve_scene(scene)
        if target is self._active_scene:
            return target

        self._transitioning = True
        try:
            previous = self._active_scene
            if previous is not None:
                self._active_scene = None
                previous._unload()
            target._load()
            self._active_scene = target
        finally:
            self._transitioning = False
        return target

    def unload_scene(self, scene: Scene | str) -> None:
        self._ensure_not_transitioning()
        target = self._resolve_scene(scene)
        if target is not self._active_scene:
            return
        self._transitioning = True
        try:
            self._active_scene = None
            target._unload()
        finally:
            self._transitioning = False

    def unload_active_scene(self) -> None:
        self._ensure_not_transitioning()
        if self._active_scene is None:
            return
        scene = self._active_scene
        self._transitioning = True
        try:
            self._active_scene = None
            scene._unload()
        finally:
            self._transitioning = False

    def remove_scene(self, scene: Scene | str) -> None:
        self._ensure_not_transitioning()
        target = self._resolve_scene(scene)
        self._transitioning = True
        try:
            if target is self._active_scene:
                self._active_scene = None
                target._unload()
            errors: list[Exception] = []
            for game_object in tuple(target.objects):
                if game_object.scene is target:
                    try:
                        target.destroy_object(game_object, recursive=True)
                    except Exception as exc:
                        errors.append(exc)
            self._scenes.pop(target.name)
            target._dispose()
            target._manager = None
            if errors:
                raise errors[0]
        finally:
            self._transitioning = False

    def update(self, delta_time: float) -> None:
        if self._active_scene is not None:
            self._active_scene.update(delta_time)

    def render(self, renderer: Renderer) -> None:
        if self._active_scene is not None:
            self._active_scene.render(renderer)

    def _resolve_scene(self, scene: Scene | str) -> Scene:
        if isinstance(scene, str):
            target = self._scenes.get(scene)
            if target is None:
                raise EngineError(f"Unknown scene {scene!r}")
            return target
        if not isinstance(scene, Scene) or self._scenes.get(scene.name) is not scene:
            raise EngineError("Scene is not registered with this scene manager")
        return scene

    def _ensure_not_transitioning(self) -> None:
        if self._transitioning:
            raise EngineError("Scene transitions cannot be nested inside scene lifecycle callbacks")
