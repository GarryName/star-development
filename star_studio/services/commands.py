from __future__ import annotations

from typing import Any

from PySide6.QtGui import QUndoCommand

from star_studio.services.scene_service import SceneModel


class SceneCommand(QUndoCommand):
    """Base command that mutates a :class:`SceneModel` and can undo/redo."""

    def __init__(self, scene: SceneModel, text: str) -> None:
        super().__init__(text)
        self._scene = scene

    @property
    def scene(self) -> SceneModel:
        return self._scene


class SetTransformCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, field: str, old_value: Any, new_value: Any) -> None:
        super().__init__(scene, f"Set {field}")
        self._object_id = object_id
        self._field = field
        self._old_value = old_value
        self._new_value = new_value

    def redo(self) -> None:
        self._apply(self._new_value)

    def undo(self) -> None:
        self._apply(self._old_value)

    def _apply(self, value: Any) -> None:
        if self._field == "position":
            x, y = value
            self.scene.set_position(self._object_id, float(x), float(y))
        elif self._field == "rotation":
            self.scene.set_rotation(self._object_id, float(value))
        elif self._field == "scale":
            x, y = value
            self.scene.set_scale(self._object_id, float(x), float(y))


class SetPropertyCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, field: str, old_value: Any, new_value: Any) -> None:
        super().__init__(scene, f"Set {field}")
        self._object_id = object_id
        self._field = field
        self._old_value = old_value
        self._new_value = new_value

    def redo(self) -> None:
        self._apply(self._new_value)

    def undo(self) -> None:
        self._apply(self._old_value)

    def _apply(self, value: Any) -> None:
        if self._field == "active":
            self.scene.set_active(self._object_id, bool(value))
        elif self._field == "layer":
            self.scene.set_layer(self._object_id, str(value))
        elif self._field == "draw_priority":
            self.scene.set_draw_priority(self._object_id, int(value))
        elif self._field == "tags":
            self.scene.set_tags(self._object_id, list(value))

class AddObjectCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_model) -> None:
        super().__init__(scene, "Create object")
        self._snapshot = object_model.to_dict()

    def redo(self) -> None:
        from star_studio.services.scene_service import ObjectModel

        restored = ObjectModel.from_dict(self._snapshot)
        self.scene.objects[restored.id] = restored

    def undo(self) -> None:
        from star_studio.services.scene_service import ObjectModel

        restored = ObjectModel.from_dict(self._snapshot)
        self.scene.objects.pop(restored.id, None)



class RemoveObjectCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_model) -> None:
        super().__init__(scene, "Delete object")
        self._object_model = object_model
        self._object_id = object_model.id
        self._snapshot = object_model.to_dict()

    def redo(self) -> None:
        self.scene.remove_object(self._object_id, recursive=False)

    def undo(self) -> None:
        from star_studio.services.scene_service import ObjectModel

        restored = ObjectModel.from_dict(self._snapshot)
        self.scene.objects[restored.id] = restored


class RenameObjectCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, old_name: str, new_name: str) -> None:
        super().__init__(scene, "Rename object")
        self._object_id = object_id
        self._old_name = old_name
        self._new_name = new_name

    def redo(self) -> None:
        self.scene.rename_object(self._object_id, self._new_name)

    def undo(self) -> None:
        self.scene.rename_object(self._object_id, self._old_name)


class SetParentCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, old_parent: str | None, new_parent: str | None) -> None:
        super().__init__(scene, "Reparent object")
        self._object_id = object_id
        self._old_parent = old_parent
        self._new_parent = new_parent

    def redo(self) -> None:
        self.scene.set_parent(self._object_id, self._new_parent)

    def undo(self) -> None:
        self.scene.set_parent(self._object_id, self._old_parent)


class AddComponentCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, index: int, component_type: str, properties: dict[str, Any]) -> None:
        super().__init__(scene, "Add component")
        self._object_id = object_id
        self._index = index
        self._component_type = component_type
        self._properties = properties

    def redo(self) -> None:
        self.scene.add_component(self._object_id, self._component_type, dict(self._properties))

    def undo(self) -> None:
        self.scene.remove_component(self._object_id, self._index)


class RemoveComponentCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, index: int, component_type: str, properties: dict[str, Any]) -> None:
        super().__init__(scene, "Remove component")
        self._object_id = object_id
        self._index = index
        self._component_type = component_type
        self._properties = properties

    def redo(self) -> None:
        self.scene.remove_component(self._object_id, self._index)

    def undo(self) -> None:
        self.scene.add_component(self._object_id, self._component_type, dict(self._properties))


class SetComponentPropertyCommand(SceneCommand):
    def __init__(self, scene: SceneModel, object_id: str, index: int, key: str, old_value: Any, new_value: Any) -> None:
        super().__init__(scene, "Edit component property")
        self._object_id = object_id
        self._index = index
        self._key = key
        self._old_value = old_value
        self._new_value = new_value

    def redo(self) -> None:
        self.scene.set_component_property(self._object_id, self._index, self._key, self._new_value)

    def undo(self) -> None:
        self.scene.set_component_property(self._object_id, self._index, self._key, self._old_value)
