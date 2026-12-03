from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from star_engine.errors import EngineError
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    from star_engine.scene.game_object import GameObject

ViewportLike = tuple[int, int, int, int]
BoundsLike = tuple[int | float, int | float, int | float, int | float]


def _finite(value: int | float, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _rect(value: ViewportLike | None) -> pygame.Rect | None:
    if value is None:
        return None
    if not isinstance(value, tuple) or len(value) != 4:
        raise TypeError("viewport must be an (x, y, width, height) tuple or None")
    if any(type(part) is not int for part in value):
        raise TypeError("viewport coordinates and dimensions must be integers")
    if value[2] <= 0 or value[3] <= 0:
        raise ValueError("viewport width and height must be positive")
    return pygame.Rect(*value)


class Camera2D:
    """A 2D world camera with optional target following and world boundaries."""

    def __init__(
        self,
        position: VectorLike = Vector2(),
        *,
        zoom: int | float = 1.0,
        rotation: int | float = 0.0,
        viewport: ViewportLike | None = None,
        boundaries: BoundsLike | None = None,
        follow_smoothing: int | float = 0.0,
    ) -> None:
        self._position = Vector2.coerce(position, "position")
        self._zoom = self._positive(zoom, "zoom")
        self._rotation = _finite(rotation, "rotation")
        self._viewport = _rect(viewport)
        self._boundaries: tuple[float, float, float, float] | None = None
        self._follow_smoothing = self._non_negative(follow_smoothing, "follow_smoothing")
        self._target: GameObject | None = None
        self._last_surface_size: tuple[int, int] | None = None
        self._render_offset = Vector2()
        self.boundaries = boundaries

    @property
    def position(self) -> Vector2:
        return self._position

    @position.setter
    def position(self, value: VectorLike) -> None:
        self._position = Vector2.coerce(value, "position")

    @property
    def zoom(self) -> float:
        return self._zoom

    @zoom.setter
    def zoom(self, value: int | float) -> None:
        self._zoom = self._positive(value, "zoom")

    @property
    def rotation(self) -> float:
        return self._rotation

    @rotation.setter
    def rotation(self, value: int | float) -> None:
        self._rotation = _finite(value, "rotation")

    @property
    def viewport(self) -> ViewportLike | None:
        return None if self._viewport is None else tuple(self._viewport)

    @viewport.setter
    def viewport(self, value: ViewportLike | None) -> None:
        self._viewport = _rect(value)

    @property
    def boundaries(self) -> tuple[float, float, float, float] | None:
        return self._boundaries

    @boundaries.setter
    def boundaries(self, value: BoundsLike | None) -> None:
        if value is None:
            self._boundaries = None
            return
        if not isinstance(value, tuple) or len(value) != 4:
            raise TypeError("boundaries must be an (x, y, width, height) tuple or None")
        x, y, width, height = (
            _finite(part, "boundary coordinate") for part in value
        )
        if width <= 0 or height <= 0:
            raise ValueError("Boundary width and height must be positive")
        self._boundaries = (x, y, width, height)

    @property
    def follow_smoothing(self) -> float:
        return self._follow_smoothing

    @follow_smoothing.setter
    def follow_smoothing(self, value: int | float) -> None:
        self._follow_smoothing = self._non_negative(value, "follow_smoothing")

    @property
    def follow_target(self) -> GameObject | None:
        return self._target

    @property
    def render_offset(self) -> Vector2:
        """Transient camera-space offset for effects such as screen shake."""
        return self._render_offset

    @render_offset.setter
    def render_offset(self, value: VectorLike) -> None:
        self._render_offset = Vector2.coerce(value, "render_offset")

    def move(self, offset: VectorLike) -> None:
        self.position = self.position + Vector2.coerce(offset, "offset")

    def follow(
        self,
        target: GameObject | None,
        *,
        smoothing: int | float | None = None,
    ) -> None:
        if target is not None:
            from star_engine.scene.game_object import GameObject

            if not isinstance(target, GameObject):
                raise TypeError("Camera follow target must be a GameObject or None")
            if target.destroyed:
                raise EngineError("Camera cannot follow a destroyed game object")
        if smoothing is not None:
            self.follow_smoothing = smoothing
        self._target = target
        if target is not None and self.follow_smoothing == 0:
            self.position = target.transform.world_position

    def update(
        self,
        delta_time: int | float,
        *,
        viewport_size: tuple[int, int] | None = None,
    ) -> None:
        elapsed = _finite(delta_time, "delta_time")
        if elapsed < 0:
            raise ValueError("delta_time must be non-negative")
        if viewport_size is not None:
            self._validate_surface_size(viewport_size)
            self._last_surface_size = viewport_size
        target = self._target
        if target is not None:
            if target.destroyed:
                self._target = None
            else:
                target_position = target.transform.world_position
                if self.follow_smoothing == 0:
                    self.position = target_position
                else:
                    amount = 1.0 - math.exp(-elapsed / self.follow_smoothing)
                    self.position = self.position + (target_position - self.position) * amount
        self._apply_boundaries()

    def world_to_screen(
        self,
        point: VectorLike,
        *,
        viewport_size: tuple[int, int] | None = None,
    ) -> Vector2:
        viewport = self._resolve_viewport(viewport_size)
        world = Vector2.coerce(point, "point")
        local = self._rotate(world - (self.position + self.render_offset), -self.rotation) * self.zoom
        return Vector2(
            viewport.centerx + local.x,
            viewport.centery + local.y,
        )

    def screen_to_world(
        self,
        point: VectorLike,
        *,
        viewport_size: tuple[int, int] | None = None,
    ) -> Vector2:
        viewport = self._resolve_viewport(viewport_size)
        screen = Vector2.coerce(point, "point")
        local = Vector2(
            screen.x - viewport.centerx,
            screen.y - viewport.centery,
        ) / self.zoom
        return self.position + self.render_offset + self._rotate(local, self.rotation)

    def viewport_rect(self, surface_size: tuple[int, int]) -> pygame.Rect:
        self._validate_surface_size(surface_size)
        self._last_surface_size = surface_size
        return self._viewport or pygame.Rect(0, 0, *surface_size)

    def _resolve_viewport(self, viewport_size: tuple[int, int] | None) -> pygame.Rect:
        if viewport_size is not None:
            return self.viewport_rect(viewport_size)
        if self._viewport is not None:
            return self._viewport
        if self._last_surface_size is not None:
            return pygame.Rect(0, 0, *self._last_surface_size)
        raise EngineError(
            "Camera coordinate conversion requires a viewport or a rendered surface size"
        )

    def _apply_boundaries(self) -> None:
        if self._boundaries is None:
            return
        x, y, width, height = self._boundaries
        viewport = self._resolve_viewport(None) if (
            self._viewport is not None or self._last_surface_size is not None
        ) else None
        if viewport is None:
            return
        radians = math.radians(self.rotation)
        cosine, sine = abs(math.cos(radians)), abs(math.sin(radians))
        half_width = (
            cosine * viewport.width + sine * viewport.height
        ) / (2 * self.zoom)
        half_height = (
            sine * viewport.width + cosine * viewport.height
        ) / (2 * self.zoom)
        min_x, max_x = x + half_width, x + width - half_width
        min_y, max_y = y + half_height, y + height - half_height
        if min_x > max_x:
            min_x = max_x = x + width / 2
        if min_y > max_y:
            min_y = max_y = y + height / 2
        self.position = (
            min(max(self.position.x, min_x), max_x),
            min(max(self.position.y, min_y), max_y),
        )

    @staticmethod
    def _rotate(vector: Vector2, degrees: float) -> Vector2:
        radians = math.radians(degrees)
        cosine, sine = math.cos(radians), math.sin(radians)
        return Vector2(
            vector.x * cosine - vector.y * sine,
            vector.x * sine + vector.y * cosine,
        )

    @staticmethod
    def _validate_surface_size(size: tuple[int, int]) -> None:
        if (
            not isinstance(size, tuple)
            or len(size) != 2
            or any(type(value) is not int or value <= 0 for value in size)
        ):
            raise ValueError("viewport_size must contain two positive integers")

    @staticmethod
    def _positive(value: int | float, name: str) -> float:
        number = _finite(value, name)
        if number <= 0:
            raise ValueError(f"{name} must be positive")
        return number

    @staticmethod
    def _non_negative(value: int | float, name: str) -> float:
        number = _finite(value, name)
        if number < 0:
            raise ValueError(f"{name} must be non-negative")
        return number
