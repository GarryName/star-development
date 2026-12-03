from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from star_engine.errors import EngineError
from star_engine.project import GameProject
from star_engine.scene.transform import Vector2


@dataclass
class TransformModel:
    position: list[float] = field(default_factory=lambda: [0.0, 0.0])
    rotation: float = 0.0
    scale: list[float] = field(default_factory=lambda: [1.0, 1.0])

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": [float(self.position[0]), float(self.position[1])],
            "rotation": float(self.rotation),
            "scale": [float(self.scale[0]), float(self.scale[1])],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TransformModel":
        position = data.get("position", [0.0, 0.0]) if isinstance(data, dict) else [0.0, 0.0]
        scale = data.get("scale", [1.0, 1.0]) if isinstance(data, dict) else [1.0, 1.0]
        return cls(
            position=[float(position[0]), float(position[1])],
            rotation=float(data.get("rotation", 0.0)) if isinstance(data, dict) else 0.0,
            scale=[float(scale[0]), float(scale[1])],
        )

    def as_vector(self, name: str) -> Vector2:
        values = getattr(self, name)
        return Vector2(float(values[0]), float(values[1]))


@dataclass
class ComponentModel:
    type: str
    properties: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "properties": dict(self.properties)}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ComponentModel":
        return cls(
            type=str(data.get("type", "")),
            properties=dict(data.get("properties", {})) if isinstance(data.get("properties"), dict) else {},
        )


@dataclass
class ObjectModel:
    id: str
    name: str
    tags: list[str] = field(default_factory=list)
    active: bool = True
    layer: str = "default"
    draw_priority: int = 0
    parent_id: str | None = None
    transform: TransformModel = field(default_factory=TransformModel)
    components: list[ComponentModel] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tags": list(self.tags),
            "active": self.active,
            "layer": self.layer,
            "draw_priority": self.draw_priority,
            "parent": self.parent_id,
            "transform": self.transform.to_dict(),
            "components": [component.to_dict() for component in self.components],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ObjectModel":
        if not isinstance(data, dict):
            data = {}
        return cls(
            id=str(data.get("id", uuid.uuid4().hex)),
            name=str(data.get("name", "GameObject")),
            tags=[str(tag) for tag in data.get("tags", []) if isinstance(tag, str)]
            if isinstance(data.get("tags", []), list)
            else [],
            active=bool(data.get("active", True)),
            layer=str(data.get("layer", "default")),
            draw_priority=int(data.get("draw_priority", 0)),
            parent_id=data.get("parent"),
            transform=TransformModel.from_dict(data.get("transform", {})),
            components=[ComponentModel.from_dict(c) for c in data.get("components", []) if isinstance(c, dict)],
        )


@dataclass
class LayerModel:
    identifier: str
    order: int = 0
    visible: bool = True
    enabled: bool = True
    opacity: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "order": self.order,
            "visible": self.visible,
            "enabled": self.enabled,
            "opacity": float(self.opacity),
        }

    @classmethod
    def from_dict(cls, data: Any) -> "LayerModel":
        if isinstance(data, str):
            return cls(identifier=data)
        if not isinstance(data, dict):
            data = {}
        return cls(
            identifier=str(data.get("identifier", "default")),
            order=int(data.get("order", 0)),
            visible=bool(data.get("visible", True)),
            enabled=bool(data.get("enabled", True)),
            opacity=float(data.get("opacity", 1.0)),
        )


class SceneModel:
    """Editable in-memory scene model that serializes to/from the project scene JSON."""

    def __init__(self, name: str = "main") -> None:
        self.name = name
        self.camera = None
        self.layers: dict[str, LayerModel] = {"default": LayerModel("default", 0)}
        self.objects: dict[str, ObjectModel] = {}

    # ------------------------------------------------------------------ load/save
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SceneModel":
        scene = cls(name=str(data.get("name", "main")) if isinstance(data, dict) else "main")
        if not isinstance(data, dict):
            return scene
        scene.camera = data.get("camera")
        layers = data.get("layers", [])
        if isinstance(layers, dict):
            scene.layers = {identifier: LayerModel.from_dict(value) for identifier, value in layers.items()}
        else:
            scene.layers = {LayerModel.from_dict(layer).identifier: LayerModel.from_dict(layer) for layer in layers}
        if "default" not in scene.layers:
            scene.layers["default"] = LayerModel("default", 0)
        objects = data.get("objects", [])
        if isinstance(objects, dict):
            objects = list(objects.values())
        scene.objects = {
            ObjectModel.from_dict(obj).id: ObjectModel.from_dict(obj)
            for obj in objects
            if isinstance(obj, dict)
        }
        return scene

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "camera": self.camera,
            "layers": [
                layer.to_dict() for layer in sorted(self.layers.values(), key=lambda layer: layer.order)
            ],
            "objects": [obj.to_dict() for obj in self.objects.values()],
        }

    # ------------------------------------------------------------------ queries
    def get_object(self, object_id: str) -> ObjectModel | None:
        return self.objects.get(object_id)

    def get_object_by_name(self, name: str) -> ObjectModel | None:
        for obj in self.objects.values():
            if obj.name == name:
                return obj
        return None

    def root_objects(self) -> list[ObjectModel]:
        return [obj for obj in self.objects.values() if obj.parent_id is None]

    def children(self, object_id: str) -> list[ObjectModel]:
        return [obj for obj in self.objects.values() if obj.parent_id == object_id]

    def has_cycle(self, object_id: str, parent_id: str | None) -> bool:
        if parent_id is None:
            return False
        current: str | None = parent_id
        seen = set()
        while current is not None and current not in seen:
            if current == object_id:
                return True
            seen.add(current)
            current = self.objects.get(current).parent_id if current in self.objects else None
        return False

    def unique_name(self, base: str = "GameObject") -> str:
        if self.get_object_by_name(base) is None:
            return base
        suffix = 2
        while self.get_object_by_name(f"{base} ({suffix})") is not None:
            suffix += 1
        return f"{base} ({suffix})"
    # ------------------------------------------------------------------ mutations
    def add_object(
        self,
        name: str | None = None,
        *,
        active: bool = True,
        layer: str = "default",
        draw_priority: int = 0,
        parent_id: str | None = None,
    ) -> ObjectModel:
        if layer not in self.layers:
            raise EngineError(f"Unknown render layer {layer!r}")
        if parent_id is not None and parent_id not in self.objects:
            raise EngineError(f"Unknown parent object {parent_id!r}")
        object_name = self.unique_name(name if name else "GameObject")
        game_object = ObjectModel(
            id=uuid.uuid4().hex,
            name=object_name,
            active=active,
            layer=layer,
            draw_priority=draw_priority,
            parent_id=parent_id,
        )
        self.objects[game_object.id] = game_object
        return game_object

    def remove_object(self, object_id: str, recursive: bool = False) -> None:
        if object_id not in self.objects:
            return
        if not recursive:
            for child in self.children(object_id):
                child.parent_id = None
        ids_to_remove = [object_id]
        if recursive:
            stack = [object_id]
            while stack:
                current = stack.pop()
                ids_to_remove.append(current)
                stack.extend(child.id for child in self.children(current))
        for object_id in ids_to_remove:
            self.objects.pop(object_id, None)

    def rename_object(self, object_id: str, new_name: str) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        if not new_name or not new_name.strip():
            raise EngineError("Object name must be non-empty")
        if self.get_object_by_name(new_name) is not None and self.get_object_by_name(new_name).id != object_id:
            raise EngineError(f"An object named {new_name!r} already exists")
        game_object.name = new_name.strip()

    def set_parent(self, object_id: str, parent_id: str | None, *, keep_world: bool = True) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        if parent_id is not None and parent_id not in self.objects:
            raise EngineError(f"Unknown parent object {parent_id!r}")
        if parent_id is not None and self.has_cycle(object_id, parent_id):
            raise EngineError("Parenting would create a circular hierarchy")
        game_object.parent_id = parent_id


    def set_active(self, object_id: str, active: bool) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.active = bool(active)

    def set_tags(self, object_id: str, tags: list[str]) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise EngineError("Object tags must be a list of strings")
        normalized = []
        seen = set()
        for tag in tags:
            value = tag.strip()
            if value and value.casefold() not in seen:
                normalized.append(value)
                seen.add(value.casefold())
        game_object.tags = normalized

    def set_layer(self, object_id: str, layer: str) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        if layer not in self.layers:
            raise EngineError(f"Unknown render layer {layer!r}")
        game_object.layer = layer

    def set_draw_priority(self, object_id: str, draw_priority: int) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.draw_priority = int(draw_priority)

    def set_position(self, object_id: str, x: float, y: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.position = [float(x), float(y)]

    def set_rotation(self, object_id: str, rotation: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.rotation = float(rotation)

    def set_scale(self, object_id: str, x: float, y: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.scale = [float(x), float(y)]

    def translate(self, object_id: str, dx: float, dy: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.position[0] += float(dx)
        game_object.transform.position[1] += float(dy)

    def rotate(self, object_id: str, degrees: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.rotation += float(degrees)

    def scale_by(self, object_id: str, sx: float, sy: float) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        game_object.transform.scale[0] *= float(sx)
        game_object.transform.scale[1] *= float(sy)

    def add_component(self, object_id: str, type_name: str, properties: dict[str, Any] | None = None) -> ComponentModel:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        component = ComponentModel(type=type_name, properties=dict(properties or {}))
        game_object.components.append(component)
        return component

    def remove_component(self, object_id: str, index: int) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        del game_object.components[index]

    def set_component_property(self, object_id: str, index: int, key: str, value: Any) -> None:
        game_object = self.objects.get(object_id)
        if game_object is None:
            raise EngineError(f"Unknown object {object_id!r}")
        if index < 0 or index >= len(game_object.components):
            raise EngineError("Component index out of range")
        game_object.components[index].properties[key] = value

    # ------------------------------------------------------------------ persistence
    def save(self, project: GameProject, name: str) -> None:
        project.save_scene(name, self.to_dict())

    @classmethod
    def load(cls, project: GameProject, name: str) -> "SceneModel":
        data = project.load_scene(name)
        return cls.from_dict(data)
