from __future__ import annotations

import math
from contextlib import nullcontext
from typing import TYPE_CHECKING

from star_engine.errors import EngineError
from star_engine.scene.game_object import GameObject
from star_engine.scene.render_layer import RenderLayer

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer
    from star_engine.graphics.camera import Camera2D
    from star_engine.physics.world import PhysicsWorld


class Scene:
    """A loadable collection of game objects with lifecycle hooks."""

    def __init__(self, name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Scene name must be a non-empty string")
        self._name = name
        self._manager = None
        self._objects: dict[str, GameObject] = {}
        self._loaded = False
        self._camera: Camera2D | None = None
        self._layers: dict[str, RenderLayer] = {
            "default": RenderLayer("default", 0)
        }
        self._parallax_background = None
        self._physics_world: PhysicsWorld | None = None

    @property
    def loaded(self) -> bool:
        return self._loaded

    @property
    def name(self) -> str:
        return self._name

    @property
    def objects(self) -> tuple[GameObject, ...]:
        return tuple(self._objects.values())

    @property
    def layers(self) -> tuple[RenderLayer, ...]:
        return tuple(sorted(self._layers.values(), key=lambda layer: layer.order))

    @property
    def parallax_background(self):
        return self._parallax_background

    @parallax_background.setter
    def parallax_background(self, value) -> None:
        from star_engine.graphics.parallax import ParallaxBackground

        if value is not None and not isinstance(value, ParallaxBackground):
            raise TypeError("parallax_background must be a ParallaxBackground or None")
        self._parallax_background = value

    def create_layer(
        self,
        identifier: str,
        order: int,
        *,
        visible: bool = True,
        enabled: bool = True,
        opacity: int | float = 1.0,
    ) -> RenderLayer:
        if identifier in self._layers:
            raise EngineError(f"Render layer {identifier!r} already exists")
        layer = RenderLayer(
            identifier,
            order,
            visible=visible,
            enabled=enabled,
            opacity=opacity,
        )
        self._layers[identifier] = layer
        return layer

    def get_layer(self, identifier: str) -> RenderLayer:
        if not isinstance(identifier, str):
            raise TypeError("Render layer identifier must be a string")
        try:
            return self._layers[identifier]
        except KeyError as exc:
            raise EngineError(f"Unknown render layer {identifier!r}") from exc

    @property
    def camera(self) -> Camera2D | None:
        return self._camera

    @camera.setter
    def camera(self, value: Camera2D | None) -> None:
        from star_engine.graphics.camera import Camera2D

        if value is not None and not isinstance(value, Camera2D):
            raise TypeError("scene camera must be a Camera2D or None")
        self._camera = value

    @property
    def physics_world(self) -> PhysicsWorld:
        if self._physics_world is None:
            from star_engine.physics.world import PhysicsWorld

            self._physics_world = PhysicsWorld(self)
            if self._loaded:
                self._physics_world._activate()
        return self._physics_world

    @property
    def has_physics_world(self) -> bool:
        return self._physics_world is not None

    def create_object(
        self,
        name: str | None = None,
        *,
        active: bool = True,
        parent: GameObject | None = None,
        layer: str = "default",
        draw_priority: int = 0,
    ) -> GameObject:
        if name is None:
            name = self._available_default_name()
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Game object name must be a non-empty string")
        if self.get_object(name) is not None:
            raise EngineError(f"Game object named {name!r} already exists in scene {self.name!r}")
        self.get_layer(layer)
        if parent is not None and (not isinstance(parent, GameObject) or parent.scene is not self):
            raise EngineError("Parent must belong to this scene")

        game_object = GameObject(
            name,
            active=active,
            layer=layer,
            draw_priority=draw_priority,
        )
        game_object._scene = self
        self._objects[game_object.id] = game_object
        try:
            if parent is not None:
                game_object.set_parent(parent, keep_world=False)
            game_object._start_components()
        except Exception as exc:
            try:
                self.destroy_object(game_object, recursive=True)
            except Exception as cleanup_error:
                exc.add_note(f"Object creation cleanup also failed: {cleanup_error}")
            raise
        return game_object

    def get_object(self, identifier: str) -> GameObject | None:
        if not isinstance(identifier, str):
            raise TypeError("Game object lookup key must be a string")
        by_id = self._objects.get(identifier)
        if by_id is not None:
            return by_id
        return next((obj for obj in self._objects.values() if obj.name == identifier), None)

    def find_objects(self, name: str) -> tuple[GameObject, ...]:
        if not isinstance(name, str):
            raise TypeError("Game object name must be a string")
        return tuple(obj for obj in self._objects.values() if obj.name == name)

    def destroy_object(self, game_object: GameObject, *, recursive: bool = False) -> None:
        if not isinstance(game_object, GameObject):
            raise TypeError("Expected a GameObject")
        if type(recursive) is not bool:
            raise TypeError("recursive must be a boolean")
        if game_object.scene is not self or self._objects.get(game_object.id) is not game_object:
            raise EngineError("Game object does not belong to this scene")
        if game_object.destroyed:
            return

        errors: list[Exception] = []
        children = tuple(game_object.children)
        for child in children:
            if recursive:
                try:
                    self.destroy_object(child, recursive=True)
                except Exception as exc:
                    errors.append(exc)
            else:
                try:
                    child.set_parent(None, keep_world=True)
                except Exception as exc:
                    errors.append(exc)
                    child.set_parent(None, keep_world=False)
        if game_object.parent is not None:
            game_object.parent._children.remove(game_object)
            game_object._parent = None
        self._objects.pop(game_object.id, None)
        game_object._scene = None
        game_object._active = False
        game_object._destroyed = True
        try:
            game_object._destroy_components()
        except Exception as exc:
            errors.append(exc)
        if errors:
            raise errors[0]

    def update(self, delta_time: float) -> None:
        if not self._loaded:
            raise EngineError(f"Cannot update unloaded scene {self.name!r}")
        if type(delta_time) not in (int, float):
            raise ValueError("delta_time must be a finite non-negative number")
        if type(delta_time) is float and not math.isfinite(delta_time):
            raise ValueError("delta_time must be a finite non-negative number")
        try:
            elapsed = float(delta_time)
        except OverflowError as exc:
            raise ValueError("delta_time must be a finite non-negative number") from exc
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("delta_time must be a finite non-negative number")
        self.on_update(elapsed)
        if not self._loaded:
            return
        for game_object in tuple(self._objects.values()):
            if not self._loaded:
                break
            if self._objects.get(game_object.id) is game_object:
                game_object._update(elapsed)
        if self._loaded and self._physics_world is not None:
            self._physics_world.update(elapsed)
        if self._loaded and self._camera is not None:
            self._camera.update(elapsed)

    def render(self, renderer: Renderer) -> None:
        if not self._loaded:
            raise EngineError(f"Cannot render unloaded scene {self.name!r}")
        with renderer.world(self._camera):
            if self._parallax_background is not None:
                self._parallax_background.render(renderer, self._camera)
            self.on_render(renderer)
            if not self._loaded:
                return
            ordered_objects = sorted(
                enumerate(tuple(self._objects.values())),
                key=lambda entry: (
                    self._layers[entry[1].layer].order,
                    entry[1].draw_priority,
                    self._sprite_depth(entry[1]),
                    entry[0],
                ),
            )
            for _, game_object in ordered_objects:
                if not self._loaded:
                    break
                if self._objects.get(game_object.id) is game_object:
                    layer = self._layers[game_object.layer]
                    if layer.active:
                        from star_engine.physics.rigid_body import RigidBody2D

                        body = game_object.get_component(RigidBody2D)
                        interpolation = (
                            body._render_interpolated(self._physics_world.interpolation_alpha)
                            if body is not None and self._physics_world is not None
                            else nullcontext()
                        )
                        with renderer.opacity(layer.opacity):
                            with interpolation:
                                if renderer.camera is not None:
                                    from star_engine.graphics.sprite import SpriteComponent
                                    sprite = game_object.get_component(SpriteComponent)
                                    if sprite is not None:
                                        bounds = sprite.world_bounds()
                                        if bounds is not None and not renderer.world_rect_visible(bounds):
                                            continue
                                game_object._render(renderer)

    def on_load(self) -> None:
        """Called whenever this scene becomes the active loaded scene."""

    def on_unload(self) -> None:
        """Called whenever this scene stops being the active loaded scene."""

    def on_update(self, delta_time: float) -> None:
        """Scene-level update hook, called before game-object updates."""

    def on_render(self, renderer: Renderer) -> None:
        """Scene-level draw hook, called before component rendering."""

    def _load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            if self._physics_world is not None:
                self._physics_world._activate()
            self.on_load()
            for game_object in tuple(self._objects.values()):
                game_object._start_components()
            for game_object in tuple(self._objects.values()):
                game_object._scene_lifecycle("on_scene_load")
            if self._physics_world is not None:
                self._physics_world._activate()
        except Exception as exc:
            for game_object in tuple(self._objects.values()):
                try:
                    game_object._scene_lifecycle("on_scene_unload")
                except Exception as cleanup_error:
                    exc.add_note(f"Scene-load cleanup also failed: {cleanup_error}")
            if self._physics_world is not None:
                self._physics_world._deactivate()
            self._loaded = False
            raise

    def _unload(self) -> None:
        if not self._loaded:
            return
        error: Exception | None = None
        try:
            try:
                self.on_unload()
            except Exception as exc:
                error = exc
            for game_object in tuple(self._objects.values()):
                try:
                    game_object._scene_lifecycle("on_scene_unload")
                except Exception as exc:
                    error = error or exc
        finally:
            if self._physics_world is not None:
                self._physics_world._deactivate()
            self._loaded = False
        if error is not None:
            raise error

    def _dispose(self) -> None:
        if self._physics_world is not None:
            self._physics_world.cleanup()
            self._physics_world = None

    def _available_default_name(self) -> str:
        base = "GameObject"
        if self.get_object(base) is None:
            return base
        suffix = 2
        while self.get_object(f"{base} ({suffix})") is not None:
            suffix += 1
        return f"{base} ({suffix})"

    @staticmethod
    def _sprite_depth(game_object: GameObject) -> float:
        from star_engine.graphics.sprite import SpriteComponent

        sprite = game_object.get_component(SpriteComponent)
        return 0.0 if sprite is None else sprite.depth
