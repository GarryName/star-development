from __future__ import annotations

import math
from collections.abc import Sequence

import pygame

from star_engine.errors import EngineError
from star_engine.graphics.camera import Camera2D
from star_engine.graphics.parallax import ParallaxLayer
from star_engine.graphics.renderer import Renderer
from star_engine.graphics.sprite import SpriteComponent
from star_engine.graphics.text import TextRenderer
from star_engine.input.input_manager import InputManager
from star_engine.scene.component import Component
from star_engine.scene.transform import Vector2


def _finite(value: int | float, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _positive(value: int | float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def _color(value: tuple[int, ...], name: str) -> tuple[int, ...]:
    if not isinstance(value, tuple) or len(value) not in (3, 4):
        raise TypeError(f"{name} must be an RGB or RGBA tuple")
    if any(type(channel) is not int or not 0 <= channel <= 255 for channel in value):
        raise ValueError(f"{name} channels must be integers from 0 to 255")
    return value


class SpriteFade(Component):
    """Fade an attached SpriteComponent to an opacity over a duration."""

    def __init__(self, opacity: int | float, duration: int | float) -> None:
        super().__init__()
        self.opacity = _finite(opacity, "opacity")
        if not 0 <= self.opacity <= 1:
            raise ValueError("opacity must be between zero and one")
        self.duration = _finite(duration, "duration")
        if self.duration < 0:
            raise ValueError("duration must be non-negative")
        self._sprite: SpriteComponent | None = None

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError("SpriteFade requires a SpriteComponent")
        self._sprite.fade_to(self.opacity, self.duration)


class SpriteBlink(Component):
    """Toggle sprite visibility at a fixed frequency for a finite duration."""

    def __init__(self, frequency: int | float = 8, *, duration: int | float = 1) -> None:
        super().__init__()
        self.frequency = _positive(frequency, "frequency")
        self.duration = _positive(duration, "duration")
        self.elapsed = 0.0
        self._sprite: SpriteComponent | None = None
        self._original_visible = True
        self._state = True
        self._next_toggle = 0.0

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError("SpriteBlink requires a SpriteComponent")
        self._original_visible = self._sprite.visible
        self._state = self._original_visible

    def on_update(self, delta_time: float) -> None:
        if self._sprite is None or self.elapsed >= self.duration:
            return
        self.elapsed = min(self.duration, self.elapsed + delta_time)
        interval = 0.5 / self.frequency
        while self.elapsed >= self._next_toggle + interval and self._next_toggle < self.duration:
            self._next_toggle += interval
            self._state = not self._state
        self._sprite.visible = self._state if self.elapsed < self.duration else self._original_visible

    def on_destroy(self) -> None:
        if self._sprite is not None:
            self._sprite.visible = self._original_visible


class SpritePulse(Component):
    """Pulse an attached sprite's scale around its configured base scale."""

    def __init__(self, amplitude: int | float = 0.1, *, frequency: int | float = 1) -> None:
        super().__init__()
        self.amplitude = _finite(amplitude, "amplitude")
        if not 0 <= self.amplitude <= 1:
            raise ValueError("amplitude must be between zero and one")
        self.frequency = _positive(frequency, "frequency")
        self.elapsed = 0.0
        self._sprite: SpriteComponent | None = None
        self._base_scale = (1.0, 1.0)

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError("SpritePulse requires a SpriteComponent")
        self._base_scale = self._sprite.scale

    def on_update(self, delta_time: float) -> None:
        if self._sprite is None:
            return
        self.elapsed += delta_time
        multiplier = 1 + self.amplitude * math.sin(math.tau * self.frequency * self.elapsed)
        self._sprite.scale = (
            self._base_scale[0] * multiplier,
            self._base_scale[1] * multiplier,
        )

    def on_destroy(self) -> None:
        if self._sprite is not None:
            self._sprite.scale = self._base_scale


class SpriteTintCycle(Component):
    """Cycle an attached sprite through RGB colors with linear interpolation."""

    def __init__(self, colors: Sequence[tuple[int, ...]], *, duration: int | float = 1) -> None:
        super().__init__()
        if not isinstance(colors, Sequence) or isinstance(colors, (str, bytes)) or len(colors) < 2:
            raise ValueError("colors must contain at least two RGB or RGBA values")
        selected = tuple(_color(color, "color") for color in colors)
        if len({len(color) for color in selected}) != 1:
            raise ValueError("all cycle colors must use the same channel count")
        self.colors = selected
        self.duration = _positive(duration, "duration")
        self.elapsed = 0.0
        self._sprite: SpriteComponent | None = None
        self._original_tint: tuple[int, ...] | None = None

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError("SpriteTintCycle requires a SpriteComponent")
        self._original_tint = self._sprite.tint

    def on_update(self, delta_time: float) -> None:
        if self._sprite is None:
            return
        self.elapsed = (self.elapsed + delta_time) % self.duration
        position = self.elapsed / self.duration * len(self.colors)
        index = int(position) % len(self.colors)
        amount = position - int(position)
        first, second = self.colors[index], self.colors[(index + 1) % len(self.colors)]
        self._sprite.tint = tuple(
            round(a + (b - a) * amount) for a, b in zip(first, second)
        )

    def on_destroy(self) -> None:
        if self._sprite is not None:
            self._sprite.tint = self._original_tint


class DepthFromY(Component):
    """Keep SpriteComponent depth synchronized with world Y for top-down sorting."""

    def __init__(self, *, multiplier: int | float = 1, offset: int | float = 0) -> None:
        super().__init__()
        self.multiplier = _finite(multiplier, "multiplier")
        self.offset = _finite(offset, "offset")
        self._sprite: SpriteComponent | None = None
        self._original_depth = 0.0

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError("DepthFromY requires a SpriteComponent")
        self._original_depth = self._sprite.depth

    def on_update(self, delta_time: float) -> None:
        if self._sprite is not None:
            self._sprite.depth = (
                self.game_object.transform.world_position.y * self.multiplier + self.offset
            )

    def on_destroy(self) -> None:
        if self._sprite is not None:
            self._sprite.depth = self._original_depth


class TextDisplay(Component):
    """Render cached, camera-aware text at the owning object's world position."""

    def __init__(
        self,
        text: str,
        *,
        size: int = 20,
        color: tuple[int, ...] = (255, 255, 255),
        font_name: str | None = None,
        bold: bool = False,
        italic: bool = False,
        antialias: bool = True,
    ) -> None:
        super().__init__()
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if type(size) is not int or size <= 0:
            raise ValueError("size must be a positive integer")
        if font_name is not None and not isinstance(font_name, str):
            raise TypeError("font_name must be a string or None")
        if any(type(value) is not bool for value in (bold, italic, antialias)):
            raise TypeError("bold, italic, and antialias must be booleans")
        self.text = text
        self.size = size
        self.color = _color(color, "color")
        self.font_name = font_name
        self.bold = bold
        self.italic = italic
        self.antialias = antialias
        self._renderer: Renderer | None = None
        self._text_renderer: TextRenderer | None = None

    def on_render(self, renderer: Renderer) -> None:
        if self._renderer is not renderer:
            self._renderer = renderer
            self._text_renderer = TextRenderer(renderer)
        if self._text_renderer is None:
            raise EngineError("TextDisplay failed to initialize its renderer")
        position = self.game_object.transform.world_position
        self._text_renderer.draw_text(
            self.text,
            position.x,
            position.y,
            size=self.size,
            color=self.color,
            font_name=self.font_name,
            bold=self.bold,
            italic=self.italic,
            antialias=self.antialias,
        )


class CameraFollow(Component):
    """Bind the owning GameObject as target of the active scene Camera2D."""

    def __init__(self, *, smoothing: int | float | None = None) -> None:
        super().__init__()
        if smoothing is not None:
            smoothing = _finite(smoothing, "smoothing")
            if smoothing < 0:
                raise ValueError("smoothing must be non-negative")
        self.smoothing = smoothing
        self._camera: Camera2D | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None or scene.camera is None:
            raise EngineError("CameraFollow requires a scene with an active Camera2D")
        self._camera = scene.camera
        self._camera.follow(self.game_object, smoothing=self.smoothing)

    def on_destroy(self) -> None:
        if self._camera is not None and self._camera.follow_target is self.game_object:
            self._camera.follow(None)
        self._camera = None


class CameraShake(Component):
    """Apply a deterministic decaying two-axis shake through Camera2D render_offset."""

    def __init__(
        self,
        amplitude: int | float = 8,
        duration: int | float = 0.25,
        *,
        frequency: int | float = 25,
    ) -> None:
        super().__init__()
        self.amplitude = _finite(amplitude, "amplitude")
        if self.amplitude < 0:
            raise ValueError("amplitude must be non-negative")
        self.duration = _positive(duration, "duration")
        self.frequency = _positive(frequency, "frequency")
        self.elapsed = self.duration
        self._camera: Camera2D | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None or scene.camera is None:
            raise EngineError("CameraShake requires a scene with an active Camera2D")
        self._camera = scene.camera

    def shake(self, amplitude: int | float | None = None, duration: int | float | None = None) -> None:
        if amplitude is not None:
            selected = _finite(amplitude, "amplitude")
            if selected < 0:
                raise ValueError("amplitude must be non-negative")
            self.amplitude = selected
        if duration is not None:
            self.duration = _positive(duration, "duration")
        self.elapsed = 0.0

    def on_update(self, delta_time: float) -> None:
        if self._camera is None:
            return
        if self.elapsed >= self.duration:
            self._camera.render_offset = Vector2()
            return
        self.elapsed = min(self.duration, self.elapsed + delta_time)
        fade = 1 - self.elapsed / self.duration
        angle = self.elapsed * self.frequency * math.tau
        self._camera.render_offset = Vector2(
            math.sin(angle) * self.amplitude * fade,
            math.cos(angle * 1.37) * self.amplitude * fade,
        )

    def on_destroy(self) -> None:
        if self._camera is not None:
            self._camera.render_offset = Vector2()
        self._camera = None

    def on_scene_unload(self) -> None:
        if self._camera is not None:
            self._camera.render_offset = Vector2()


class CameraBounds(Component):
    """Set camera world boundaries and restore the previous bounds on removal."""

    def __init__(self, camera: Camera2D, boundaries: tuple[int | float, int | float, int | float, int | float]) -> None:
        super().__init__()
        if not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D")
        if not isinstance(boundaries, tuple) or len(boundaries) != 4:
            raise TypeError("boundaries must be an (x, y, width, height) tuple")
        x, y, width, height = (_finite(value, "boundary") for value in boundaries)
        if width <= 0 or height <= 0:
            raise ValueError("boundary width and height must be positive")
        self.camera = camera
        self.boundaries = (x, y, width, height)
        self._previous = camera.boundaries

    def on_start(self) -> None:
        self._previous = self.camera.boundaries
        self.camera.boundaries = self.boundaries

    def on_destroy(self) -> None:
        self.camera.boundaries = self._previous


class CameraZoomOnAction(Component):
    """Tween the active scene camera's zoom when a mapped action is pressed."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        zoom: int | float,
        *,
        duration: int | float = 0.25,
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        self.input = input_manager
        self.action = action.strip()
        self.zoom = _positive(zoom, "zoom")
        self.duration = _positive(duration, "duration")
        self.elapsed = self.duration
        self._camera: Camera2D | None = None
        self._start_zoom = self.zoom

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None or scene.camera is None:
            raise EngineError("CameraZoomOnAction requires a scene with an active Camera2D")
        self._camera = scene.camera

    def on_update(self, delta_time: float) -> None:
        if self._camera is None:
            return
        if self.input.was_action_pressed(self.action):
            self._start_zoom = self._camera.zoom
            self.elapsed = 0
        if self.elapsed >= self.duration:
            return
        self.elapsed = min(self.duration, self.elapsed + delta_time)
        amount = self.elapsed / self.duration
        self._camera.zoom = self._start_zoom + (self.zoom - self._start_zoom) * amount


class ParallaxLayerComponent(Component):
    """Register an image-backed ParallaxLayer with the scene while this object lives."""

    def __init__(
        self,
        image: pygame.Surface,
        *,
        speed: tuple[int | float, int | float] = (1, 1),
        repeat: bool = False,
        scale: int | float | tuple[int | float, int | float] = 1,
        opacity: int | float = 1,
    ) -> None:
        super().__init__()
        if not isinstance(image, pygame.Surface):
            raise TypeError("image must be a Pygame Surface")
        self.layer = ParallaxLayer(
            image,
            speed=speed,
            repeat=repeat,
            scale=scale,
            opacity=opacity,
        )
        self._background = None

    def on_start(self) -> None:
        from star_engine.graphics.parallax import ParallaxBackground

        scene = self.game_object.scene
        if scene is None:
            raise EngineError("ParallaxLayerComponent must belong to a scene")
        if scene.parallax_background is None:
            scene.parallax_background = ParallaxBackground(scene.camera)
        self._background = scene.parallax_background
        self._background.add_layer(self.layer)

    def on_destroy(self) -> None:
        if self._background is not None:
            self._background.remove_layer(self.layer)
        self._background = None
