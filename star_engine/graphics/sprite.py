from __future__ import annotations

import math
from pathlib import Path

import pygame

from star_engine.graphics.renderer import Renderer
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.component import Component

NormalizedPoint = tuple[int | float, int | float]


def _normalized_point(value: NormalizedPoint, name: str) -> tuple[float, float]:
    if not isinstance(value, tuple) or len(value) != 2:
        raise TypeError(f"{name} must be a two-number tuple")
    if any(type(part) not in (int, float) or not 0 <= part <= 1 for part in value):
        raise ValueError(f"{name} coordinates must be between 0 and 1")
    return float(value[0]), float(value[1])


class SpriteComponent(Component):
    """Renders an asset-manager image using its game object's world transform."""

    def __init__(
        self,
        assets: AssetManager,
        image_path: str | Path,
        *,
        visible: bool = True,
        flip_x: bool = False,
        flip_y: bool = False,
        alpha: int = 255,
        tint: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
        origin: NormalizedPoint = (0.5, 0.5),
        anchor: NormalizedPoint = (0.5, 0.5),
        scale: NormalizedPoint = (1.0, 1.0),
        rotation: int | float = 0.0,
        depth: int | float = 0.0,
        opacity: int | float = 1.0,
    ) -> None:
        super().__init__()
        if not isinstance(assets, AssetManager):
            raise TypeError("assets must be an AssetManager")
        if type(visible) is not bool or type(flip_x) is not bool or type(flip_y) is not bool:
            raise TypeError("visible and flip flags must be booleans")
        if type(alpha) is not int or not 0 <= alpha <= 255:
            raise ValueError("alpha must be an integer from 0 to 255")
        if tint is not None and (
            not isinstance(tint, tuple)
            or len(tint) not in (3, 4)
            or any(type(channel) is not int or not 0 <= channel <= 255 for channel in tint)
        ):
            raise ValueError("tint must be an RGB or RGBA tuple with channels from 0 to 255")
        if not isinstance(image_path, (str, Path)) or not str(image_path).strip():
            raise ValueError("image_path must be a non-empty relative asset path")
        if (
            not isinstance(scale, tuple)
            or len(scale) != 2
            or any(type(part) not in (int, float) for part in scale)
        ):
            raise TypeError("scale must be a two-number tuple")
        self.assets = assets
        self.image_path = image_path
        self._visible = visible
        self._flip_x = flip_x
        self._flip_y = flip_y
        self._alpha = alpha
        self._tint = tint
        self._origin = _normalized_point(origin, "origin")
        self._anchor = _normalized_point(anchor, "anchor")
        self._scale = self._scale_pair(scale)
        self._rotation = self._finite(rotation, "rotation")
        self._depth = self._finite(depth, "depth")
        self._opacity = self._unit(opacity, "opacity")
        self._fade_start = self._opacity
        self._fade_target = self._opacity
        self._fade_duration = 0.0
        self._fade_elapsed = 0.0
        self._image: pygame.Surface | None = None

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("visible must be a boolean")
        self._visible = value

    @property
    def flip_x(self) -> bool:
        return self._flip_x

    @flip_x.setter
    def flip_x(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("flip_x must be a boolean")
        self._flip_x = value

    @property
    def flip_y(self) -> bool:
        return self._flip_y

    @flip_y.setter
    def flip_y(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("flip_y must be a boolean")
        self._flip_y = value

    @property
    def alpha(self) -> int:
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        if type(value) is not int or not 0 <= value <= 255:
            raise ValueError("alpha must be an integer from 0 to 255")
        self._alpha = value

    @property
    def tint(self) -> tuple[int, ...] | None:
        return self._tint

    @tint.setter
    def tint(self, value: tuple[int, int, int] | tuple[int, int, int, int] | None) -> None:
        if value is not None and (
            not isinstance(value, tuple)
            or len(value) not in (3, 4)
            or any(type(channel) is not int or not 0 <= channel <= 255 for channel in value)
        ):
            raise ValueError("tint must be an RGB or RGBA tuple with channels from 0 to 255")
        self._tint = value

    @property
    def origin(self) -> tuple[float, float]:
        return self._origin

    @origin.setter
    def origin(self, value: NormalizedPoint) -> None:
        self._origin = _normalized_point(value, "origin")

    @property
    def anchor(self) -> tuple[float, float]:
        return self._anchor

    @anchor.setter
    def anchor(self, value: NormalizedPoint) -> None:
        self._anchor = _normalized_point(value, "anchor")

    @property
    def scale(self) -> tuple[float, float]:
        return self._scale

    @scale.setter
    def scale(self, value: NormalizedPoint) -> None:
        self._scale = self._scale_pair(value)

    @property
    def rotation(self) -> float:
        return self._rotation

    @rotation.setter
    def rotation(self, value: int | float) -> None:
        self._rotation = self._finite(value, "rotation")

    @property
    def depth(self) -> float:
        return self._depth

    @depth.setter
    def depth(self, value: int | float) -> None:
        self._depth = self._finite(value, "depth")

    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: int | float) -> None:
        self._opacity = self._unit(value, "opacity")
        self._fade_start = self._opacity
        self._fade_target = self._opacity
        self._fade_duration = 0.0
        self._fade_elapsed = 0.0

    @property
    def image(self) -> pygame.Surface:
        if self._image is None:
            raise RuntimeError("Sprite image has not been loaded; attach the component first")
        return self._image

    def on_create(self) -> None:
        self._image = self.assets.load_image(self.image_path)

    def world_bounds(self) -> pygame.Rect | None:
        if self._image is None or not self._visible:
            return None
        if self.game_object is None:
            return None
        world_scale = self.game_object.transform.world_scale
        width = self._image.get_width() * abs(self._scale[0] * world_scale.x)
        height = self._image.get_height() * abs(self._scale[1] * world_scale.y)
        position = self.game_object.transform.world_position
        return pygame.Rect(
            round(position.x - width / 2),
            round(position.y - height / 2),
            max(1, round(width)),
            max(1, round(height)),
        )

    def set_image(self, image: pygame.Surface) -> None:
        """Set a displayed surface, including a cached sprite-sheet frame view."""
        if not isinstance(image, pygame.Surface):
            raise TypeError("image must be a Pygame Surface")
        self._image = image

    def fade_to(self, opacity: int | float, duration: int | float) -> None:
        target = self._unit(opacity, "opacity")
        fade_duration = self._finite(duration, "duration")
        if fade_duration < 0:
            raise ValueError("duration must be non-negative")
        self._fade_start = self.opacity
        self._fade_target = target
        self._fade_duration = fade_duration
        self._fade_elapsed = 0.0
        if fade_duration == 0:
            self.opacity = target

    def on_update(self, delta_time: float) -> None:
        if self._fade_elapsed >= self._fade_duration or self._fade_duration == 0:
            return
        if type(delta_time) not in (int, float) or not math.isfinite(delta_time) or delta_time < 0:
            raise ValueError("delta_time must be a finite non-negative number")
        self._fade_elapsed = min(self._fade_elapsed + delta_time, self._fade_duration)
        amount = self._fade_elapsed / self._fade_duration
        self._opacity = self._fade_start + (self._fade_target - self._fade_start) * amount

    def on_render(self, renderer: Renderer) -> None:
        if not self.visible:
            return
        transform = self.game_object.transform
        renderer.draw_sprite(
            self.image,
            transform.world_position,
            rotation=transform.world_rotation,
            sprite_rotation=self.rotation,
            scale=(
                transform.world_scale.x * self.scale[0],
                transform.world_scale.y * self.scale[1],
            ),
            alpha=self.alpha,
            opacity=self.opacity,
            tint=self.tint,
            flip_x=self.flip_x,
            flip_y=self.flip_y,
            origin=self.origin,
            anchor=self.anchor,
        )

    @staticmethod
    def _finite(value: int | float, name: str) -> float:
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    @staticmethod
    def _unit(value: int | float, name: str) -> float:
        number = SpriteComponent._finite(value, name)
        if not 0 <= number <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
        return number

    @classmethod
    def _scale_pair(cls, value: NormalizedPoint) -> tuple[float, float]:
        if not isinstance(value, tuple) or len(value) != 2:
            raise TypeError("scale must be a two-number tuple")
        return cls._finite(value[0], "scale"), cls._finite(value[1], "scale")
