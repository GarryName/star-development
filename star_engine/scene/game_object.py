from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar
from uuid import uuid4

from star_engine.errors import EngineError
from star_engine.scene.component import Component
from star_engine.scene.transform import Transform

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer
    from star_engine.scene.scene import Scene

ComponentT = TypeVar("ComponentT", bound=Component)


class GameObject:
    """A named scene entity with a unique ID, transform, and components."""

    def __init__(
        self,
        name: str = "GameObject",
        *,
        active: bool = True,
        layer: str = "default",
        draw_priority: int = 0,
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Game object name must be a non-empty string")
        if type(active) is not bool:
            raise TypeError("Game object active state must be a boolean")
        if not isinstance(layer, str) or not layer.strip():
            raise ValueError("Render layer identifier must be a non-empty string")
        if type(draw_priority) is not int:
            raise TypeError("Draw priority must be an integer")
        self._id = str(uuid4())
        self._name = name
        self._active = active
        self._layer = layer
        self._draw_priority = draw_priority
        self._destroyed = False
        self._scene: Scene | None = None
        self._parent: GameObject | None = None
        self._children: list[GameObject] = []
        self._components: list[Component] = []
        self._component_cache: dict[type, tuple[Component, ...]] = {}
        self._transform = Transform()
        self._components.append(self._transform)
        try:
            self._transform._attach(self)
        except Exception:
            self._components.clear()
            raise

    @property
    def scene(self) -> Scene | None:
        return self._scene

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def transform(self) -> Transform:
        return self._transform

    @property
    def layer(self) -> str:
        return self._layer

    @layer.setter
    def layer(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Render layer identifier must be a non-empty string")
        if self._scene is not None:
            self._scene.get_layer(value)
        self._layer = value

    @property
    def draw_priority(self) -> int:
        return self._draw_priority

    @draw_priority.setter
    def draw_priority(self, value: int) -> None:
        if type(value) is not int:
            raise TypeError("Draw priority must be an integer")
        self._draw_priority = value

    @property
    def active(self) -> bool:
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("Game object active state must be a boolean")
        if self._destroyed and value:
            raise EngineError("A destroyed game object cannot be activated")
        self._active = value
        if value:
            self._start_components()

    @property
    def active_in_hierarchy(self) -> bool:
        return (
            self._active
            and not self._destroyed
            and (self._parent is None or self._parent.active_in_hierarchy)
        )

    @property
    def destroyed(self) -> bool:
        return self._destroyed

    @property
    def parent(self) -> GameObject | None:
        return self._parent

    @property
    def children(self) -> tuple[GameObject, ...]:
        return tuple(self._children)

    @property
    def components(self) -> tuple[Component, ...]:
        return tuple(self._components)

    def set_parent(self, parent: GameObject | None, *, keep_world: bool = True) -> None:
        self._ensure_alive()
        if parent is not None:
            if not isinstance(parent, GameObject):
                raise TypeError("Parent must be a GameObject or None")
            parent._ensure_alive()
            if parent is self:
                raise EngineError("A game object cannot be its own parent")
            if parent.scene is not self.scene:
                raise EngineError("Parent and child must belong to the same scene")
            ancestor = parent
            while ancestor is not None:
                if ancestor is self:
                    raise EngineError("Parenting would create a circular hierarchy")
                ancestor = ancestor.parent
        if type(keep_world) is not bool:
            raise TypeError("keep_world must be a boolean")
        if self._parent is parent:
            return

        world_position = self.transform.world_position
        world_rotation = self.transform.world_rotation
        world_scale = self.transform.world_scale
        if keep_world and parent is not None:
            new_position = parent.transform.inverse_transform_point(world_position)
            parent_scale = parent.transform.world_scale
            if parent_scale.x == 0 or parent_scale.y == 0:
                raise EngineError("Cannot preserve world transform under a parent with zero scale")
            new_rotation = world_rotation - parent.transform.world_rotation
            new_scale = world_scale / parent_scale
        elif keep_world:
            new_position = world_position
            new_rotation = world_rotation
            new_scale = world_scale

        old_parent = self._parent
        if old_parent is not None:
            old_parent._children.remove(self)
        self._parent = parent
        if parent is not None:
            parent._children.append(self)
        if keep_world:
            self.transform.position = new_position
            self.transform.rotation = new_rotation
            self.transform.scale = new_scale
        self._start_components()

    def add_component(self, component: ComponentT) -> ComponentT:
        self._ensure_alive()
        if not isinstance(component, Component):
            raise TypeError("Game object components must inherit from Component")
        if isinstance(component, Transform):
            raise EngineError("Game objects already have a Transform component")
        if any(type(existing) is type(component) for existing in self._components):
            if not component.allow_multiple:
                raise EngineError(
                    f"Component {type(component).__name__} cannot be attached more than once"
                )
        self._components.append(component)
        self._component_cache.clear()
        try:
            component._attach(self)
            self._start_components()
        except Exception:
            if component in self._components:
                self._components.remove(component)
            if component._game_object is self:
                component._destroy()
            raise
        return component

    def get_component(self, component_type: type[ComponentT]) -> ComponentT | None:
        if not isinstance(component_type, type) or not issubclass(component_type, Component):
            raise TypeError("component_type must be a Component subclass")
        matches = self._component_cache.get(component_type)
        if matches is None:
            matches = tuple(
                component for component in self._components
                if isinstance(component, component_type)
            )
            self._component_cache[component_type] = matches
        return matches[0] if matches else None

    def get_components(self, component_type: type[ComponentT]) -> tuple[ComponentT, ...]:
        if not isinstance(component_type, type) or not issubclass(component_type, Component):
            raise TypeError("component_type must be a Component subclass")
        matches = self._component_cache.get(component_type)
        if matches is None:
            matches = tuple(
                component
                for component in self._components
                if isinstance(component, component_type)
            )
            self._component_cache[component_type] = matches
        return matches

    def remove_component(self, component: Component) -> None:
        self._ensure_alive()
        if component is self.transform:
            raise EngineError("A game object's Transform component cannot be removed")
        if component not in self._components:
            raise EngineError("Component is not attached to this game object")
        self._components.remove(component)
        self._component_cache.clear()
        component._destroy()

    def destroy(self, *, recursive: bool = False) -> None:
        if type(recursive) is not bool:
            raise TypeError("recursive must be a boolean")
        if self._destroyed:
            return
        if self._scene is not None:
            self._scene.destroy_object(self, recursive=recursive)
        else:
            self._destroy_detached(recursive)

    def _update(self, delta_time: float) -> None:
        if not self.active_in_hierarchy:
            return
        self._start_components()
        for component in tuple(self._components):
            if (
                component in self._components
                and component.enabled
                and component._started
                and not component._destroyed
                and self.active_in_hierarchy
                and (self._scene is None or self._scene.loaded)
            ):
                component.on_update(delta_time)

    def _render(self, renderer: Renderer) -> None:
        if not self.active_in_hierarchy:
            return
        for component in tuple(self._components):
            if (
                component in self._components
                and component.enabled
                and component._started
                and not component._destroyed
                and self.active_in_hierarchy
                and (self._scene is None or self._scene.loaded)
            ):
                component.on_render(renderer)

    def _scene_lifecycle(self, method_name: str) -> None:
        error: Exception | None = None
        for component in tuple(self._components):
            try:
                getattr(component, method_name)()
            except Exception as exc:
                error = error or exc
        if error is not None:
            raise error

    def _start_components(self) -> None:
        if self._scene is None or not self._scene.loaded or not self.active_in_hierarchy:
            return
        for component in tuple(self._components):
            if component in self._components and component.enabled:
                component._start()
        for child in tuple(self._children):
            child._start_components()

    def _destroy_detached(self, recursive: bool) -> None:
        if self._destroyed:
            return
        children = tuple(self._children)
        if recursive:
            for child in children:
                child._destroy_detached(True)
        else:
            for child in children:
                child.set_parent(None, keep_world=True)
        if self._parent is not None:
            self._parent._children.remove(self)
            self._parent = None
        self._destroyed = True
        self._active = False
        self._destroy_components()

    def _destroy_components(self) -> None:
        self._component_cache.clear()
        error: Exception | None = None
        for component in reversed(tuple(self._components)):
            try:
                component._destroy()
            except Exception as exc:
                error = error or exc
        self._components.clear()
        if error is not None:
            raise error

    def _ensure_alive(self) -> None:
        if self._destroyed:
            raise EngineError("Game object has been destroyed")
