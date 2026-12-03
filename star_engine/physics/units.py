from __future__ import annotations

import math
from typing import TypeAlias

from star_engine.scene.transform import Vector2, VectorLike


class PhysicsUnits:
    """Converts STAR's y-down pixel coordinates to physics y-up units."""

    def __init__(self, pixels_per_unit: int | float = 100.0) -> None:
        if type(pixels_per_unit) not in (int, float) or not math.isfinite(pixels_per_unit):
            raise ValueError("pixels_per_unit must be a finite positive number")
        if pixels_per_unit <= 0:
            raise ValueError("pixels_per_unit must be a finite positive number")
        self._scale = float(pixels_per_unit)

    @property
    def pixels_per_unit(self) -> float:
        return self._scale

    def to_physics_position(self, value: VectorLike) -> tuple[float, float]:
        point = Vector2.coerce(value, "position")
        return point.x / self._scale, -point.y / self._scale

    def to_engine_position(self, value: tuple[int | float, int | float]) -> Vector2:
        self._validate_pair(value, "physics position")
        return Vector2(value[0] * self._scale, -value[1] * self._scale)

    def to_physics_vector(self, value: VectorLike) -> tuple[float, float]:
        return self.to_physics_position(value)

    def to_engine_vector(self, value: tuple[int | float, int | float]) -> Vector2:
        return self.to_engine_position(value)

    @staticmethod
    def to_physics_angle(degrees: int | float) -> float:
        angle = PhysicsUnits._finite(degrees, "angle")
        return -math.radians(angle)

    @staticmethod
    def to_engine_angle(radians: int | float) -> float:
        return -math.degrees(PhysicsUnits._finite(radians, "angle"))

    def to_physics_length(self, pixels: int | float) -> float:
        return self._finite(pixels, "length") / self._scale

    def to_engine_length(self, units: int | float) -> float:
        return self._finite(units, "length") * self._scale

    @staticmethod
    def _finite(value: int | float, name: str) -> float:
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    @classmethod
    def _validate_pair(cls, value, name: str) -> None:
        if not isinstance(value, tuple) or len(value) != 2:
            raise TypeError(f"{name} must be a two-number tuple")
        cls._finite(value[0], name)
        cls._finite(value[1], name)
