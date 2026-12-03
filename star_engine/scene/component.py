from __future__ import annotations

from typing import TYPE_CHECKING

from star_engine.errors import EngineError

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer
    from star_engine.scene.game_object import GameObject


class Component:
    """Base type for behavior attached to a game object."""

    allow_multiple = False

    def __init__(self) -> None:
        self._game_object: GameObject | None = None
        self._enabled = True
        self._started = False
        self._starting = False
        self._destroyed = False

    @property
    def game_object(self) -> GameObject:
        if self._game_object is None:
            raise EngineError("Component is not attached to a game object")
        return self._game_object

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("Component enabled state must be a boolean")
        self._enabled = value
        if value and self._game_object is not None:
            self._game_object._start_components()

    def on_create(self) -> None:
        """Called once when this component is attached."""

    def on_start(self) -> None:
        """Called once before the component first updates in a loaded scene."""

    def on_update(self, delta_time: float) -> None:
        """Called on each update while the component and object are active."""

    def on_render(self, renderer: Renderer) -> None:
        """Called after scene updates to draw this component, if needed."""

    def on_scene_load(self) -> None:
        """Called whenever the owning scene becomes active."""

    def on_scene_unload(self) -> None:
        """Called whenever the owning scene stops being active."""

    def on_destroy(self) -> None:
        """Called once when the component is removed or its object is destroyed."""

    def _attach(self, game_object: GameObject) -> None:
        if self._game_object is not None or self._destroyed:
            raise EngineError("A component can only be attached once")
        self._game_object = game_object
        try:
            self.on_create()
        except Exception:
            self._game_object = None
            raise

    def _start(self) -> None:
        if self._started or self._starting or self._destroyed or not self._enabled:
            return
        self._starting = True
        try:
            self.on_start()
            if not self._destroyed:
                self._started = True
        finally:
            self._starting = False

    def _destroy(self) -> None:
        if self._destroyed:
            return
        self._destroyed = True
        try:
            self.on_destroy()
        finally:
            self._game_object = None
