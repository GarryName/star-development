import math
from contextlib import contextmanager
from collections.abc import Iterator
from collections.abc import Callable
from typing import TypeAlias

import pygame

from star_engine.core.settings import Color
from star_engine.errors import EngineError
from star_engine.graphics.camera import Camera2D
from star_engine.scene.transform import Vector2, VectorLike

Point: TypeAlias = tuple[int | float, int | float]


def _coordinate(value: int | float, name: str) -> int:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number")
    if type(value) is float and not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    coordinate = round(value)
    if not -(1 << 31) <= coordinate < (1 << 31):
        raise ValueError(f"{name} must fit a signed 32-bit integer")
    return coordinate


def _color(color: Color) -> tuple[int, ...]:
    if not isinstance(color, tuple) or len(color) not in (3, 4):
        raise ValueError("Color must be an RGB or RGBA tuple")
    if any(type(channel) is not int or not 0 <= channel <= 255 for channel in color):
        raise ValueError("Color channels must be integers from 0 to 255")
    return color


class Renderer:
    def __init__(self, surface: pygame.Surface):
        if not isinstance(surface, pygame.Surface):
            raise TypeError("surface must be a Pygame Surface")
        self._surface = surface
        self._camera: Camera2D | None = None
        self._world_base_clip: pygame.Rect | None = None
        self._opacity = 1.0
        self._particle_overlay: pygame.Surface | None = None
        self._sprite_cache: dict[tuple[object, ...], pygame.Surface] = {}
        self._sprite_cache_limit = 512

    @property
    def size(self) -> tuple[int, int]:
        return self._surface.get_size()

    @property
    def camera(self) -> Camera2D | None:
        return self._camera

    def clear(self, color: Color) -> None:
        self._surface.fill(_color(color))

    @property
    def sprite_cache_size(self) -> int:
        return len(self._sprite_cache)

    def clear_sprite_cache(self) -> None:
        self._sprite_cache.clear()

    def world_rect_visible(
        self,
        rect: pygame.Rect,
        *,
        margin: int | float = 0,
    ) -> bool:
        if self._camera is None:
            return True
        viewport = self._camera.viewport_rect(self.size)
        if margin:
            viewport = viewport.inflate(round(margin) * 2, round(margin) * 2)
        points = [
            self._camera.world_to_screen(Vector2(rect.left, rect.top)),
            self._camera.world_to_screen(Vector2(rect.right, rect.top)),
            self._camera.world_to_screen(Vector2(rect.left, rect.bottom)),
            self._camera.world_to_screen(Vector2(rect.right, rect.bottom)),
        ]
        xs = [point.x for point in points]
        ys = [point.y for point in points]
        screen_rect = pygame.Rect(
            round(min(xs)),
            round(min(ys)),
            max(1, round(max(xs) - min(xs))),
            max(1, round(max(ys) - min(ys))),
        )
        return viewport.colliderect(screen_rect)

    @contextmanager
    def world(self, camera: Camera2D | None) -> Iterator[None]:
        if camera is not None and not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D or None")
        previous_camera = self._camera
        previous_clip = self._surface.get_clip()
        previous_base_clip = self._world_base_clip
        self._camera = camera
        self._world_base_clip = previous_clip
        if camera is not None:
            camera_rect = camera.viewport_rect(self.size)
            self._surface.set_clip(previous_clip.clip(camera_rect))
        try:
            yield
        finally:
            self._camera = previous_camera
            self._world_base_clip = previous_base_clip
            self._surface.set_clip(previous_clip)

    @contextmanager
    def screen_space(self) -> Iterator[None]:
        """Temporarily draw in pixel coordinates, even inside a camera-rendered scene."""
        previous_camera = self._camera
        previous_clip = self._surface.get_clip()
        self._camera = None
        if previous_camera is not None and self._world_base_clip is not None:
            self._surface.set_clip(self._world_base_clip)
        try:
            yield
        finally:
            self._camera = previous_camera
            self._surface.set_clip(previous_clip)

    @contextmanager
    def opacity(self, factor: int | float) -> Iterator[None]:
        multiplier = self._finite(factor, "opacity")
        if not 0 <= multiplier <= 1:
            raise ValueError("opacity must be between 0 and 1")
        previous = self._opacity
        self._opacity *= multiplier
        try:
            yield
        finally:
            self._opacity = previous

    def draw_image(self, image: pygame.Surface, x: int | float, y: int | float) -> pygame.Rect:
        if not isinstance(image, pygame.Surface):
            raise TypeError("image must be a Pygame Surface")
        if self._camera is not None:
            return self.draw_sprite(image, (x, y), origin=(0.0, 0.0), anchor=(0.0, 0.0))
        if self._opacity < 1:
            return self.draw_sprite(
                image, (x, y), origin=(0.0, 0.0), anchor=(0.0, 0.0)
            )
        return self._surface.blit(image, (_coordinate(x, "x"), _coordinate(y, "y")))

    def draw_sprite(
        self,
        image: pygame.Surface,
        position: VectorLike,
        *,
        rotation: int | float = 0.0,
        sprite_rotation: int | float = 0.0,
        scale: tuple[int | float, int | float] = (1.0, 1.0),
        alpha: int = 255,
        opacity: int | float = 1.0,
        tint: Color | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
        origin: tuple[int | float, int | float] = (0.5, 0.5),
        anchor: tuple[int | float, int | float] = (0.5, 0.5),
    ) -> pygame.Rect:
        if not isinstance(image, pygame.Surface):
            raise TypeError("image must be a Pygame Surface")
        point = Vector2.coerce(position, "position")
        angle = self._finite(rotation, "rotation")
        sprite_angle = self._finite(sprite_rotation, "sprite_rotation")
        factors = self._pair(scale, "scale")
        origin_point = self._normalized_pair(origin, "origin")
        anchor_point = self._normalized_pair(anchor, "anchor")
        if type(alpha) is not int or not 0 <= alpha <= 255:
            raise ValueError("alpha must be an integer from 0 to 255")
        sprite_opacity = self._finite(opacity, "opacity")
        if not 0 <= sprite_opacity <= 1:
            raise ValueError("opacity must be between 0 and 1")
        if type(flip_x) is not bool or type(flip_y) is not bool:
            raise TypeError("flip_x and flip_y must be booleans")
        if tint is not None:
            _color(tint)
        alpha = round(alpha * sprite_opacity * self._opacity)
        if alpha == 0:
            screen_point = self._camera.world_to_screen(point) if self._camera else point
            return pygame.Rect(round(screen_point.x), round(screen_point.y), 0, 0)

        factor_x, factor_y = factors
        flipped_x = flip_x ^ (factor_x < 0)
        flipped_y = flip_y ^ (factor_y < 0)
        factor_x, factor_y = abs(factor_x), abs(factor_y)
        if factor_x == 0 or factor_y == 0:
            screen_point = self._camera.world_to_screen(point) if self._camera else point
            return pygame.Rect(round(screen_point.x), round(screen_point.y), 0, 0)

        width, height = image.get_size()
        anchor_x, anchor_y = anchor_point[0] * width, anchor_point[1] * height
        origin_x, origin_y = origin_point[0] * width, origin_point[1] * height
        if flipped_x:
            anchor_x, origin_x = width - anchor_x, width - origin_x
        if flipped_y:
            anchor_y, origin_y = height - anchor_y, height - origin_y

        pivot_offset = Vector2(
            (origin_x - anchor_x) * factor_x,
            (origin_y - anchor_y) * factor_y,
        )
        center_offset = Vector2(
            (width / 2 - origin_x) * factor_x,
            (height / 2 - origin_y) * factor_y,
        )
        world_center = point + self._rotate(pivot_offset, angle)
        world_center += self._rotate(center_offset, angle + sprite_angle)
        effective_zoom = self._camera.zoom if self._camera is not None else 1.0
        if self._camera is not None:
            screen_center = self._camera.world_to_screen(world_center)
            camera_rotation = self._camera.rotation
        else:
            screen_center = world_center
            camera_rotation = 0.0

        target_width = max(1, round(width * factor_x * effective_zoom))
        target_height = max(1, round(height * factor_y * effective_zoom))
        screen_rotation = angle + sprite_angle - camera_rotation
        cache_key = (
            id(image),
            flipped_x,
            flipped_y,
            tint,
            alpha,
            target_width,
            target_height,
            round(screen_rotation, 3),
        )
        sprite = self._sprite_cache.get(cache_key)
        if sprite is None:
            sprite = image
            if flipped_x or flipped_y or tint is not None or alpha < 255:
                sprite = image.copy()
                if flipped_x or flipped_y:
                    sprite = pygame.transform.flip(sprite, flipped_x, flipped_y)
                if tint is not None:
                    tint_color = tint if len(tint) == 4 else (*tint, 255)
                    sprite.fill(tint_color, special_flags=pygame.BLEND_RGBA_MULT)
                if alpha < 255:
                    sprite.set_alpha(alpha)
            if sprite.get_size() != (target_width, target_height):
                sprite = pygame.transform.smoothscale(sprite, (target_width, target_height))
            if screen_rotation:
                sprite = pygame.transform.rotate(sprite, -screen_rotation)
            if len(self._sprite_cache) >= self._sprite_cache_limit:
                self._sprite_cache.clear()
            self._sprite_cache[cache_key] = sprite
        return self._surface.blit(
            sprite,
            (
                _coordinate(screen_center.x - sprite.get_width() / 2, "x"),
                _coordinate(screen_center.y - sprite.get_height() / 2, "y"),
            ),
        )

    def draw_rect(
        self,
        x: int | float,
        y: int | float,
        width: int | float,
        height: int | float,
        color: Color,
        *,
        outline_width: int = 0,
    ) -> pygame.Rect:
        left = _coordinate(x, "x")
        top = _coordinate(y, "y")
        rect_width = _coordinate(width, "width")
        rect_height = _coordinate(height, "height")
        if rect_width <= 0 or rect_height <= 0:
            raise ValueError("Rectangle width and height must be positive")
        if type(outline_width) is not int or outline_width < 0:
            raise ValueError("outline_width must be a non-negative integer")
        if self._camera is not None:
            if outline_width:
                outline_width = max(1, round(outline_width * self._camera.zoom))
        if self._camera is not None:
            corners = (
                self._camera.world_to_screen((left, top)),
                self._camera.world_to_screen((left + rect_width, top)),
                self._camera.world_to_screen((left + rect_width, top + rect_height)),
                self._camera.world_to_screen((left, top + rect_height)),
            )
            points = tuple((_coordinate(point.x, "x"), _coordinate(point.y, "y")) for point in corners)
            draw_color = _color(color)
            return self._draw_primitive(
                draw_color,
                lambda surface, selected_color: pygame.draw.polygon(
                    surface, selected_color, points, outline_width
                ),
            )
        rect = (left, top, rect_width, rect_height)
        draw_color = _color(color)
        return self._draw_primitive(
            draw_color,
            lambda surface, selected_color: pygame.draw.rect(
                surface, selected_color, rect, outline_width
            ),
        )

    def draw_circle(
        self,
        x: int | float,
        y: int | float,
        radius: int | float,
        color: Color,
        width: int = 0,
    ) -> pygame.Rect:
        center = (_coordinate(x, "x"), _coordinate(y, "y"))
        circle_radius = _coordinate(radius, "radius")
        if circle_radius <= 0:
            raise ValueError("Circle radius must be positive")
        if type(width) is not int or width < 0:
            raise ValueError("Circle line width must be a non-negative integer")
        if self._camera is not None:
            center_world = Vector2(*center)
            center_screen = self._camera.world_to_screen(center_world)
            center = (_coordinate(center_screen.x, "x"), _coordinate(center_screen.y, "y"))
            circle_radius = max(1, round(circle_radius * self._camera.zoom))
            width = round(width * self._camera.zoom)
        draw_color = _color(color)
        return self._draw_primitive(
            draw_color,
            lambda surface, selected_color: pygame.draw.circle(
                surface, selected_color, center, circle_radius, width
            ),
        )

    def draw_line(
        self,
        start: Point,
        end: Point,
        color: Color,
        width: int = 1,
    ) -> pygame.Rect:
        if type(width) is not int or width < 1:
            raise ValueError("Line width must be a positive integer")
        first = (_coordinate(start[0], "start x"), _coordinate(start[1], "start y"))
        second = (_coordinate(end[0], "end x"), _coordinate(end[1], "end y"))
        if self._camera is not None:
            first_world = self._camera.world_to_screen(first)
            second_world = self._camera.world_to_screen(second)
            first = (_coordinate(first_world.x, "start x"), _coordinate(first_world.y, "start y"))
            second = (_coordinate(second_world.x, "end x"), _coordinate(second_world.y, "end y"))
            width = max(1, round(width * self._camera.zoom))
        try:
            draw_color = _color(color)
            return self._draw_primitive(
                draw_color,
                lambda surface, selected_color: pygame.draw.line(
                    surface, selected_color, first, second, width
                ),
            )
        except (IndexError, TypeError) as exc:
            raise EngineError("Line endpoints must each contain an x and y coordinate") from exc

    def draw_ellipse(
        self,
        x: int | float,
        y: int | float,
        width: int | float,
        height: int | float,
        color: Color,
        *,
        outline_width: int = 0,
    ) -> pygame.Rect:
        rect = self._scaled_rect(x, y, width, height)
        if type(outline_width) is not int or outline_width < 0:
            raise ValueError("outline_width must be a non-negative integer")
        if self._camera is not None:
            if outline_width:
                outline_width = max(1, round(outline_width * self._camera.zoom))
            center_x = self._finite(x, "x") + self._finite(width, "width") / 2
            center_y = self._finite(y, "y") + self._finite(height, "height") / 2
            world_points = [
                (
                    center_x + self._finite(width, "width") / 2 * math.cos(index * math.tau / 48),
                    center_y + self._finite(height, "height") / 2 * math.sin(index * math.tau / 48),
                )
                for index in range(48)
            ]
            transformed = [self._camera.world_to_screen(point) for point in world_points]
            points = [
                (_coordinate(point.x, "x"), _coordinate(point.y, "y"))
                for point in transformed
            ]
            draw_color = _color(color)
            if outline_width:
                return self._draw_primitive(
                    draw_color,
                    lambda surface, selected_color: pygame.draw.lines(
                        surface, selected_color, True, points, outline_width
                    ),
                )
            return self._draw_primitive(
                draw_color,
                lambda surface, selected_color: pygame.draw.polygon(
                    surface, selected_color, points
                ),
            )
        draw_color = _color(color)
        return self._draw_primitive(
            draw_color,
            lambda surface, selected_color: pygame.draw.ellipse(
                surface, selected_color, rect, outline_width
            ),
        )

    def draw_polygon(
        self,
        points: tuple[Point, ...] | list[Point],
        color: Color,
        *,
        outline_width: int = 0,
    ) -> pygame.Rect:
        if not isinstance(points, (tuple, list)) or len(points) < 3:
            raise ValueError("A polygon requires at least three points")
        if type(outline_width) is not int or outline_width < 0:
            raise ValueError("outline_width must be a non-negative integer")
        coordinates = [
            (_coordinate(point[0], "x"), _coordinate(point[1], "y"))
            for point in points
        ]
        if self._camera is not None:
            transformed = [self._camera.world_to_screen(point) for point in coordinates]
            coordinates = [
                (_coordinate(point.x, "x"), _coordinate(point.y, "y"))
                for point in transformed
            ]
            outline_width = round(outline_width * self._camera.zoom)
        draw_color = _color(color)
        return self._draw_primitive(
            draw_color,
            lambda surface, selected_color: pygame.draw.polygon(
                surface, selected_color, coordinates, outline_width
            ),
        )

    def draw_outline_rect(
        self,
        x: int | float,
        y: int | float,
        width: int | float,
        height: int | float,
        color: Color,
        *,
        line_width: int = 1,
    ) -> pygame.Rect:
        if type(line_width) is not int or line_width < 1:
            raise ValueError("line_width must be a positive integer")
        return self.draw_rect(
            x,
            y,
            width,
            height,
            color,
            outline_width=line_width,
        )

    def draw_parallax(self, layer, camera: Camera2D | None = None) -> tuple[pygame.Rect, ...]:
        from star_engine.graphics.parallax import ParallaxLayer

        if not isinstance(layer, ParallaxLayer):
            raise TypeError("layer must be a ParallaxLayer")
        if camera is not None and not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D or None")
        active_camera = camera
        viewport = (
            active_camera.viewport_rect(self.size)
            if active_camera is not None
            else pygame.Rect(0, 0, *self.size)
        )
        zoom = active_camera.zoom if active_camera is not None else 1.0
        center = active_camera.position if active_camera is not None else Vector2()
        width = max(1, round(layer.image.get_width() * layer.scale[0] * zoom))
        height = max(1, round(layer.image.get_height() * layer.scale[1] * zoom))
        image = layer.scaled_image((width, height))
        scroll = Vector2(center.x * layer.speed[0], center.y * layer.speed[1])
        if active_camera is not None and active_camera.rotation:
            scroll = self._rotate(scroll, -active_camera.rotation)
        offset_x = viewport.centerx - scroll.x * zoom
        offset_y = viewport.centery - scroll.y * zoom
        positions: list[tuple[int, int]] = []
        if layer.repeat:
            start_x = viewport.left + ((offset_x - viewport.left) % width) - width
            start_y = viewport.top + ((offset_y - viewport.top) % height) - height
            y_pos = start_y
            while y_pos < viewport.bottom:
                x_pos = start_x
                while x_pos < viewport.right:
                    positions.append((round(x_pos), round(y_pos)))
                    x_pos += width
                y_pos += height
        else:
            positions.append((round(offset_x), round(offset_y)))
        previous_clip = self._surface.get_clip()
        try:
            with self.screen_space():
                self._surface.set_clip(previous_clip.clip(viewport))
                return tuple(self.draw_image(image, x, y) for x, y in positions)
        finally:
            self._surface.set_clip(previous_clip)

    def draw_particles(self, particles) -> int:
        """Render particle records through one reusable transparent overlay.

        Each record contains (world position, diameter, RGBA color, rotation,
        optional texture, opacity). Particle updates stay outside the renderer.
        """
        overlay = self._particle_overlay
        if overlay is None or overlay.get_size() != self.size:
            overlay = pygame.Surface(self.size, pygame.SRCALPHA)
            self._particle_overlay = overlay
        overlay.fill((0, 0, 0, 0))
        overlay.set_clip(self._surface.get_clip())
        camera = self._camera
        drawn = 0
        try:
            for position, size, color, rotation, texture, opacity in particles:
                point = Vector2.coerce(position, "particle position")
                diameter = self._finite(size, "particle size")
                angle = self._finite(rotation, "particle rotation")
                opacity_value = self._finite(opacity, "particle opacity")
                if not 0 <= opacity_value <= 1:
                    raise ValueError("particle opacity must be between 0 and 1")
                if diameter <= 0 or opacity_value == 0 or self._opacity <= 0:
                    continue
                rgba = _color(color)
                if len(rgba) == 3:
                    rgba = (*rgba, 255)
                alpha = round(rgba[3] * opacity_value * self._opacity)
                if alpha <= 0:
                    continue
                if camera is not None:
                    screen = camera.world_to_screen(point)
                    diameter *= camera.zoom
                    camera_rotation = camera.rotation
                else:
                    screen = point
                    camera_rotation = 0.0
                center = (_coordinate(screen.x, "particle x"), _coordinate(screen.y, "particle y"))
                if texture is None:
                    radius = max(1, round(diameter / 2))
                    pygame.draw.circle(
                        overlay,
                        (rgba[0], rgba[1], rgba[2], alpha),
                        center,
                        radius,
                    )
                else:
                    if not isinstance(texture, pygame.Surface):
                        raise TypeError("Particle texture must be a Pygame Surface or None")
                    source_width, source_height = texture.get_size()
                    longest_side = max(source_width, source_height)
                    target_size = (
                        max(1, round(source_width * diameter / longest_side)),
                        max(1, round(source_height * diameter / longest_side)),
                    )
                    sprite = texture.copy()
                    sprite.fill((rgba[0], rgba[1], rgba[2], 255), special_flags=pygame.BLEND_RGBA_MULT)
                    sprite.set_alpha(alpha)
                    if sprite.get_size() != target_size:
                        sprite = pygame.transform.smoothscale(sprite, target_size)
                    total_rotation = angle - camera_rotation
                    if total_rotation:
                        sprite = pygame.transform.rotate(sprite, -total_rotation)
                    overlay.blit(
                        sprite,
                        (center[0] - sprite.get_width() // 2, center[1] - sprite.get_height() // 2),
                    )
                drawn += 1
        finally:
            overlay.set_clip(None)
        if drawn:
            self._surface.blit(overlay, (0, 0))
        return drawn

    def _scaled_rect(
        self,
        x: int | float,
        y: int | float,
        width: int | float,
        height: int | float,
    ) -> pygame.Rect:
        left, top = _coordinate(x, "x"), _coordinate(y, "y")
        rect_width, rect_height = _coordinate(width, "width"), _coordinate(height, "height")
        if rect_width <= 0 or rect_height <= 0:
            raise ValueError("Drawing width and height must be positive")
        if self._camera is None:
            return pygame.Rect(left, top, rect_width, rect_height)
        first = self._camera.world_to_screen((left, top))
        second = self._camera.world_to_screen((left + rect_width, top + rect_height))
        return pygame.Rect(
            _coordinate(min(first.x, second.x), "x"),
            _coordinate(min(first.y, second.y), "y"),
            max(1, _coordinate(abs(second.x - first.x), "width")),
            max(1, _coordinate(abs(second.y - first.y), "height")),
        )

    def _draw_primitive(
        self,
        color: tuple[int, ...],
        draw: Callable[[pygame.Surface, tuple[int, ...]], pygame.Rect],
    ) -> pygame.Rect:
        source_alpha = color[3] if len(color) == 4 else 255
        effective_opacity = self._opacity
        if source_alpha == 0 or effective_opacity == 0:
            return pygame.Rect(0, 0, 0, 0)
        if source_alpha == 255 and effective_opacity == 1:
            return draw(self._surface, color)
        overlay = pygame.Surface(self.size, pygame.SRCALPHA)
        result = draw(overlay, color)
        if effective_opacity < 1:
            overlay.set_alpha(round(effective_opacity * 255))
        self._surface.blit(overlay, (0, 0))
        return result

    @staticmethod
    def _finite(value: int | float, name: str) -> float:
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    @classmethod
    def _pair(cls, value: tuple[int | float, int | float], name: str) -> tuple[float, float]:
        if not isinstance(value, tuple) or len(value) != 2:
            raise TypeError(f"{name} must be a two-number tuple")
        return cls._finite(value[0], name), cls._finite(value[1], name)

    @classmethod
    def _normalized_pair(
        cls,
        value: tuple[int | float, int | float],
        name: str,
    ) -> tuple[float, float]:
        pair = cls._pair(value, name)
        if any(part < 0 or part > 1 for part in pair):
            raise ValueError(f"{name} coordinates must be between 0 and 1")
        return pair

    @staticmethod
    def _rotate(vector: Vector2, degrees: float) -> Vector2:
        radians = math.radians(degrees)
        cosine, sine = math.cos(radians), math.sin(radians)
        return Vector2(
            vector.x * cosine - vector.y * sine,
            vector.x * sine + vector.y * cosine,
        )
