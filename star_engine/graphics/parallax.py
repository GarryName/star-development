from __future__ import annotations

import math

import pygame

from star_engine.graphics.camera import Camera2D

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer


class ParallaxLayer:
    """One camera-relative background image."""

    def __init__(
        self,
        image: pygame.Surface,
        *,
        speed: tuple[int | float, int | float] = (1.0, 1.0),
        repeat: bool = False,
        scale: int | float | tuple[int | float, int | float] = 1.0,
        opacity: int | float = 1.0,
    ) -> None:
        if not isinstance(image, pygame.Surface):
            raise TypeError("Parallax image must be a Pygame Surface")
        if type(repeat) is not bool:
            raise TypeError("repeat must be a boolean")
        self.image = image
        self._speed = self._pair(speed, "speed")
        self._repeat = repeat
        if type(scale) in (int, float):
            self._scale = self._pair((scale, scale), "scale")
        else:
            self._scale = self._pair(scale, "scale")
        if any(value <= 0 for value in self._scale):
            raise ValueError("Parallax scale values must be positive")
        self._opacity = self._unit(opacity, "opacity")
        self._scaled_cache: dict[tuple[int, int, float], pygame.Surface] = {}

    @property
    def speed(self) -> tuple[float, float]:
        return self._speed

    @speed.setter
    def speed(self, value) -> None:
        self._speed = self._pair(value, "speed")

    @property
    def repeat(self) -> bool:
        return self._repeat

    @repeat.setter
    def repeat(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("repeat must be a boolean")
        self._repeat = value

    @property
    def scale(self) -> tuple[float, float]:
        return self._scale

    @scale.setter
    def scale(self, value) -> None:
        if type(value) in (int, float):
            pair = self._pair((value, value), "scale")
        else:
            pair = self._pair(value, "scale")
        if any(item <= 0 for item in pair):
            raise ValueError("Parallax scale values must be positive")
        self._scale = pair
        self._scaled_cache.clear()

    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: int | float) -> None:
        self._opacity = self._unit(value, "opacity")
        self._scaled_cache.clear()

    def scaled_image(self, size: tuple[int, int]) -> pygame.Surface:
        key = (size[0], size[1], self.opacity)
        cached = self._scaled_cache.get(key)
        if cached is not None:
            return cached
        image = self.image
        if image.get_size() != size:
            image = pygame.transform.smoothscale(image, size)
        if self.opacity < 1:
            image = image.copy()
            image.set_alpha(round(self.opacity * 255))
        self._scaled_cache[key] = image
        return image

    @staticmethod
    def _pair(value, name: str) -> tuple[float, float]:
        if not isinstance(value, tuple) or len(value) != 2:
            raise TypeError(f"{name} must be a two-number tuple")
        numbers = []
        for item in value:
            if type(item) not in (int, float):
                raise TypeError(f"{name} values must be finite numbers")
            try:
                number = float(item)
            except OverflowError as exc:
                raise ValueError(f"{name} values must be finite numbers") from exc
            if not math.isfinite(number):
                raise ValueError(f"{name} values must be finite numbers")
            numbers.append(number)
        return numbers[0], numbers[1]

    @staticmethod
    def _unit(value: int | float, name: str) -> float:
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError(f"{name} must be a finite number from 0 to 1")
        return float(value)


class ParallaxBackground:
    """Draws an ordered collection of camera-relative backgrounds."""

    def __init__(self, camera: Camera2D | None = None) -> None:
        if camera is not None and not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D or None")
        self.camera = camera
        self._layers: list[ParallaxLayer] = []
        self._visible = True

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("Parallax visibility must be a boolean")
        self._visible = value

    @property
    def layers(self) -> tuple[ParallaxLayer, ...]:
        return tuple(self._layers)

    def add_layer(self, layer: ParallaxLayer) -> ParallaxLayer:
        if not isinstance(layer, ParallaxLayer):
            raise TypeError("layer must be a ParallaxLayer")
        self._layers.append(layer)
        return layer

    def remove_layer(self, layer: ParallaxLayer) -> bool:
        if not isinstance(layer, ParallaxLayer):
            raise TypeError("layer must be a ParallaxLayer")
        try:
            self._layers.remove(layer)
        except ValueError:
            return False
        return True

    def render(self, renderer: Renderer, camera: Camera2D | None = None) -> None:
        if not self.visible:
            return
        active_camera = camera or self.camera
        with renderer.screen_space():
            for layer in self._layers:
                renderer.draw_parallax(layer, active_camera)
