from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, TypeAlias

from star_engine.errors import EngineError
from star_engine.scene.component import Component

if TYPE_CHECKING:
    from star_engine.scene.game_object import GameObject

def _number(value: int | float, name: str) -> float:
    if type(value) not in (int, float):
        raise TypeError(f"{name} must be a number")
    if type(value) is float and not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    try:
        converted = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(converted):
        raise ValueError(f"{name} must be finite")
    return converted


@dataclass(frozen=True, slots=True)
class Vector2:
    """Immutable 2D vector used for local and world transform values."""

    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _number(self.x, "x"))
        object.__setattr__(self, "y", _number(self.y, "y"))

    @classmethod
    def coerce(cls, value: VectorLike, name: str = "vector") -> Vector2:
        if isinstance(value, cls):
            return value
        if not isinstance(value, tuple) or len(value) != 2:
            raise TypeError(f"{name} must be a Vector2 or an (x, y) tuple")
        return cls(value[0], value[1])

    def __add__(self, other: Vector2) -> Vector2:
        if not isinstance(other, Vector2):
            return NotImplemented
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vector2) -> Vector2:
        if not isinstance(other, Vector2):
            return NotImplemented
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, other: Vector2 | int | float) -> Vector2:
        if isinstance(other, Vector2):
            return Vector2(self.x * other.x, self.y * other.y)
        if type(other) in (int, float):
            factor = _number(other, "factor")
            return Vector2(self.x * factor, self.y * factor)
        return NotImplemented

    def __rmul__(self, other: int | float) -> Vector2:
        return self * other

    def __truediv__(self, other: Vector2 | int | float) -> Vector2:
        if isinstance(other, Vector2):
            if other.x == 0 or other.y == 0:
                raise ValueError("Cannot divide a vector by a zero component")
            return Vector2(self.x / other.x, self.y / other.y)
        if type(other) in (int, float):
            divisor = _number(other, "divisor")
            if divisor == 0:
                raise ValueError("Cannot divide a vector by zero")
            return Vector2(self.x / divisor, self.y / divisor)
        return NotImplemented


VectorLike: TypeAlias = Vector2 | tuple[int | float, int | float]


class Transform(Component):
    """A component describing local position, rotation, and scale."""

    def __init__(
        self,
        position: VectorLike = Vector2(),
        rotation: int | float = 0.0,
        scale: VectorLike = Vector2(1.0, 1.0),
    ) -> None:
        super().__init__()
        self._position = Vector2.coerce(position, "position")
        self._rotation = _number(rotation, "rotation")
        self._scale = Vector2.coerce(scale, "scale")

    @property
    def position(self) -> Vector2:
        return self._position

    @position.setter
    def position(self, value: VectorLike) -> None:
        self._position = Vector2.coerce(value, "position")
        self._notify_physics_body("position")

    @property
    def x(self) -> float:
        return self._position.x

    @x.setter
    def x(self, value: int | float) -> None:
        self._position = Vector2(_number(value, "x"), self._position.y)

    @property
    def y(self) -> float:
        return self._position.y

    @y.setter
    def y(self, value: int | float) -> None:
        self._position = Vector2(self._position.x, _number(value, "y"))

    @property
    def rotation(self) -> float:
        return self._rotation

    @rotation.setter
    def rotation(self, value: int | float) -> None:
        self._rotation = _number(value, "rotation")
        self._notify_physics_body("rotation")

    @property
    def scale(self) -> Vector2:
        return self._scale

    @scale.setter
    def scale(self, value: VectorLike) -> None:
        self._scale = Vector2.coerce(value, "scale")

    @property
    def world_position(self) -> Vector2:
        parent = self.game_object.parent
        if parent is None:
            return self.position
        return parent.transform.transform_point(self.position)

    @world_position.setter
    def world_position(self, value: VectorLike) -> None:
        world = Vector2.coerce(value, "world_position")
        parent = self.game_object.parent
        self.position = world if parent is None else parent.transform.inverse_transform_point(world)

    @property
    def world_rotation(self) -> float:
        parent = self.game_object.parent
        if parent is None:
            return self.rotation
        return parent.transform.world_rotation + self.rotation

    @world_rotation.setter
    def world_rotation(self, value: int | float) -> None:
        angle = _number(value, "world_rotation")
        parent = self.game_object.parent
        self.rotation = angle if parent is None else angle - parent.transform.world_rotation

    @property
    def world_scale(self) -> Vector2:
        parent = self.game_object.parent
        if parent is None:
            return self.scale
        return parent.transform.world_scale * self.scale

    @world_scale.setter
    def world_scale(self, value: VectorLike) -> None:
        world = Vector2.coerce(value, "world_scale")
        parent = self.game_object.parent
        if parent is None:
            self.scale = world
            return
        parent_scale = parent.transform.world_scale
        if parent_scale.x == 0 or parent_scale.y == 0:
            raise EngineError("Cannot set world scale below a parent with zero scale")
        self.scale = world / parent_scale

    def set_position(self, x: int | float, y: int | float) -> None:
        self.position = Vector2(x, y)

    def translate(self, x: int | float | Vector2, y: int | float | None = None) -> None:
        if isinstance(x, Vector2):
            if y is not None:
                raise TypeError("y must be omitted when translating by a Vector2")
            offset = x
        else:
            if y is None:
                raise TypeError("translate expects a Vector2 or both x and y values")
            offset = Vector2(x, y)
        self.position = self.position + offset

    def rotate(self, degrees: int | float) -> None:
        self.rotation = self.rotation + _number(degrees, "degrees")

    def set_scale(self, x: int | float, y: int | float | None = None) -> None:
        self.scale = Vector2(x, x if y is None else y)

    def scale_by(self, x: int | float, y: int | float | None = None) -> None:
        factor = Vector2(x, x if y is None else y)
        self.scale = self.scale * factor

    def transform_point(self, point: VectorLike) -> Vector2:
        local = Vector2.coerce(point, "point")
        scaled = local * self.scale
        radians = math.radians(self.rotation)
        cosine = math.cos(radians)
        sine = math.sin(radians)
        rotated = Vector2(
            scaled.x * cosine - scaled.y * sine,
            scaled.x * sine + scaled.y * cosine,
        )
        translated = rotated + self.position
        parent = self.game_object.parent
        return translated if parent is None else parent.transform.transform_point(translated)

    def inverse_transform_point(self, point: VectorLike) -> Vector2:
        world = Vector2.coerce(point, "point")
        parent = self.game_object.parent
        unparented = world if parent is None else parent.transform.inverse_transform_point(world)
        translated = unparented - self.position
        radians = math.radians(-self.rotation)
        cosine = math.cos(radians)
        sine = math.sin(radians)
        rotated = Vector2(
            translated.x * cosine - translated.y * sine,
            translated.x * sine + translated.y * cosine,
        )
        if self.scale.x == 0 or self.scale.y == 0:
            raise EngineError("Cannot invert a transform with zero scale")
        return rotated / self.scale

    def _notify_physics_body(self, field: str) -> None:
        game_object = self._game_object
        if game_object is None:
            return
        from star_engine.physics.rigid_body import RigidBody2D

        body = game_object.get_component(RigidBody2D)
        if body is not None:
            body._transform_changed(field)
