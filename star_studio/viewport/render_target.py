from __future__ import annotations

import math
from typing import Any

import pygame

from star_engine.graphics.camera import Camera2D
from star_engine.graphics.renderer import Renderer
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.transform import Vector2
from star_studio.services.scene_service import SceneModel

# Minimalist dark-forest grid and axis colors
GRID_COLOR = (32, 42, 48)
GRID_MAJOR_COLOR = (43, 54, 61)
AXIS_X_COLOR = (94, 232, 159)
AXIS_Y_COLOR = (129, 182, 255)
ORIGIN_COLOR = (234, 179, 8)     # Gold for origin crosshair
VIEWPORT_BACKGROUND = (17, 21, 25)


class RenderTarget:
    """Off-screen render target that renders a scene model with the real engine
    :class:`Renderer` and exposes the result as a QImage for Qt.

    No SDL window is created: rendering happens on an in-memory Pygame surface,
    which keeps the editor viewport separate from standalone game rendering.
    """

    def __init__(self, project_root, size: tuple[int, int] = (800, 600)) -> None:
        self._project_root = project_root
        self._assets = AssetManager(project_root)
        self._size = tuple(size)
        self._surface: pygame.Surface | None = None
        self._renderer: Renderer | None = None
        self._tile_cache: dict[tuple[str, int, int, int], pygame.Surface] = {}
        self._rebuild_surface()

    @property
    def size(self) -> tuple[int, int]:
        return self._size

    @property
    def surface(self) -> pygame.Surface:
        return self._surface

    @property
    def renderer(self) -> Renderer:
        return self._renderer

    def resize(self, width: int, height: int) -> None:
        width = max(1, int(width))
        height = max(1, int(height))
        if (width, height) != self._size:
            self._size = (width, height)
            self._rebuild_surface()

    def _rebuild_surface(self) -> None:
        self._surface = pygame.Surface(self._size)
        self._renderer = Renderer(self._surface)

    def clear(self, color: tuple[int, int, int] = VIEWPORT_BACKGROUND) -> None:
        if self._renderer is not None:
            self._renderer.clear(color)

    def render_image(
        self,
        scene: SceneModel,
        camera: Camera2D,
        selected_id: str | None = None,
        *,
        grid_visible: bool = True,
    ) -> pygame.Surface:
        assert self._surface is not None and self._renderer is not None
        surface = self._surface
        renderer = self._renderer
        renderer.clear(VIEWPORT_BACKGROUND)

        # Draw subtle infinite grid
        if grid_visible:
            self._draw_grid(surface, renderer, camera)

        # Draw X/Y axes at origin
        self._draw_axes(renderer, camera)

        with renderer.world(camera):
            self._draw_scene(scene, renderer, None)

        if selected_id is not None:
            self._draw_selection(surface, renderer, scene, camera, selected_id)

        return surface

    def _draw_grid(self, surface: pygame.Surface, renderer: Renderer, camera: Camera2D) -> None:
        """Draw a subtle infinite grid that subdivides based on zoom level."""
        zoom = camera.zoom

        # Adaptive spacing: finer grid at higher zoom
        if zoom > 2.0:
            minor_spacing = 10.0
            major_spacing = 50.0
        elif zoom > 1.0:
            minor_spacing = 25.0
            major_spacing = 100.0
        else:
            minor_spacing = 50.0
            major_spacing = 200.0

        # Grid colors adapt to zoom - fainter when zoomed out
        if zoom > 1.5:
            minor_color = (*GRID_COLOR, 120)
            major_color = (*GRID_MAJOR_COLOR, 160)
        else:
            minor_color = (*GRID_COLOR, 60)
            major_color = (*GRID_MAJOR_COLOR, 100)

        viewport_size = surface.get_size()
        if not viewport_size or viewport_size[0] == 0 or viewport_size[1] == 0:
            return

        # Convert viewport corners to world coordinates
        screen_top_left = Vector2(0, 0)
        screen_bottom_right = Vector2(float(viewport_size[0]), float(viewport_size[1]))
        world_top_left = camera.screen_to_world(screen_top_left)
        world_bottom_right = camera.screen_to_world(screen_bottom_right)

        min_x = math.floor(world_top_left.x / minor_spacing) * minor_spacing
        max_x = math.ceil(world_bottom_right.x / minor_spacing) * minor_spacing
        min_y = math.floor(world_top_left.y / minor_spacing) * minor_spacing
        max_y = math.ceil(world_bottom_right.y / minor_spacing) * minor_spacing

        with renderer.world(None):
            # Draw minor grid lines
            x = min_x
            while x <= max_x:
                if abs(x) < 0.001:
                    x += minor_spacing
                    continue
                screen_start = camera.world_to_screen(Vector2(x, min_y))
                screen_end = camera.world_to_screen(Vector2(x, max_y))
                renderer.draw_rect(
                    round(screen_start.x), round(min_y),
                    1, round(max_y - min_y),
                    minor_color[:3],
                )
                x += minor_spacing

            y = min_y
            while y <= max_y:
                if abs(y) < 0.001:
                    y += minor_spacing
                    continue
                screen_start = camera.world_to_screen(Vector2(min_x, y))
                screen_end = camera.world_to_screen(Vector2(max_x, y))
                renderer.draw_rect(
                    round(min_x), round(screen_start.y),
                    round(max_x - min_x), 1,
                    minor_color[:3],
                )
                y += minor_spacing

            # Draw major grid lines
            x = math.floor(world_top_left.x / major_spacing) * major_spacing
            while x <= max_x:
                if abs(x) < 0.001:
                    x += major_spacing
                    continue
                screen_start = camera.world_to_screen(Vector2(x, min_y))
                screen_end = camera.world_to_screen(Vector2(x, max_y))
                renderer.draw_rect(
                    round(screen_start.x), round(min_y),
                    2, round(max_y - min_y),
                    major_color[:3],
                )
                x += major_spacing

            y = math.floor(world_top_left.y / major_spacing) * major_spacing
            while y <= max_y:
                if abs(y) < 0.001:
                    y += major_spacing
                    continue
                screen_start = camera.world_to_screen(Vector2(min_x, y))
                screen_end = camera.world_to_screen(Vector2(max_x, y))
                renderer.draw_rect(
                    round(min_x), round(screen_start.y),
                    round(max_x - min_x), 2,
                    major_color[:3],
                )
                y += major_spacing

            # Draw origin crosshair
            origin_screen = camera.world_to_screen(Vector2(0, 0))
            crosshair_size = 6
            renderer.draw_rect(
                round(origin_screen.x - crosshair_size // 2),
                round(min_y),
                2,
                round(max_y - min_y),
                ORIGIN_COLOR,
            )
            renderer.draw_rect(
                round(min_x),
                round(origin_screen.y - crosshair_size // 2),
                round(max_x - min_x),
                2,
                ORIGIN_COLOR,
            )

    def _draw_axes(self, renderer: Renderer, camera: Camera2D) -> None:
        """Draw X and Y axis indicators at the world origin."""
        axis_length = 150.0

        # Draw the X and Y axes with the Studio's mint and blue accents.
        with renderer.world(None):
            start_x = -axis_length / 2
            end_x = axis_length / 2
            screen_start = camera.world_to_screen(Vector2(start_x, 0))
            screen_end = camera.world_to_screen(Vector2(end_x, 0))
            renderer.draw_rect(
                round(screen_start.x),
                round(-1),
                round(screen_end.x - screen_start.x),
                2,
                AXIS_X_COLOR,
            )

            # Draw Y axis line (vertical through origin).
            start_y = -axis_length / 2
            end_y = axis_length / 2
            screen_start = camera.world_to_screen(Vector2(0, start_y))
            screen_end = camera.world_to_screen(Vector2(0, end_y))
            renderer.draw_rect(
                round(-1),
                round(screen_start.y),
                2,
                round(screen_end.y - screen_start.y),
                AXIS_Y_COLOR,
            )

    def _draw_scene(self, scene: SceneModel, renderer: Renderer, parent_world: Vector2 | None) -> None:
        for obj in scene.root_objects():
            self._draw_object(scene, obj, renderer, parent_world)

    def _draw_object(
        self,
        scene: SceneModel,
        obj: Any,
        renderer: Renderer,
        parent_world: Vector2 | None,
    ) -> None:
        if not obj.active:
            return
        local_position = Vector2(
            float(obj.transform.position[0]),
            float(obj.transform.position[1]),
        )
        local_rotation = float(obj.transform.rotation)
        local_scale = Vector2(
            float(obj.transform.scale[0]),
            float(obj.transform.scale[1]),
        )

        if parent_world is None:
            world_position = local_position
            world_rotation = local_rotation
            world_scale = local_scale
        else:
            radians = math.radians(local_rotation)
            cosine = math.cos(radians)
            sine = math.sin(radians)
            rotated = Vector2(
                local_position.x * cosine - local_position.y * sine,
                local_position.x * sine + local_position.y * cosine,
            )
            world_scale = Vector2(
                parent_world.x * local_scale.x,
                parent_world.y * local_scale.y,
            )
            world_position = Vector2(
                parent_world.x + rotated.x * local_scale.x,
                parent_world.y + rotated.y * local_scale.y,
            )
            world_rotation = 0.0

        sprite = self._find_component(obj, "SpriteComponent")
        tilemap = self._find_component(obj, "TileMapComponent")
        tilemap_rendered = (
            self._draw_tilemap(
                tilemap, renderer, world_position, world_rotation, world_scale
            )
            if tilemap is not None
            else False
        )
        if sprite is not None:
            image_path = sprite.properties.get("image_path")
            if image_path:
                try:
                    image = self._assets.load_image(image_path)
                except Exception:
                    image = None
                if image is not None:
                    opacity = float(sprite.properties.get("opacity", 1.0))
                    alpha = int(sprite.properties.get("alpha", 255))
                    tint = sprite.properties.get("tint")
                    flip_x = bool(sprite.properties.get("flip_x", False))
                    flip_y = bool(sprite.properties.get("flip_y", False))
                    origin = tuple(sprite.properties.get("origin", (0.5, 0.5)))
                    anchor = tuple(sprite.properties.get("anchor", (0.5, 0.5)))
                    renderer.draw_sprite(
                        image,
                        world_position,
                        rotation=world_rotation,
                        scale=(world_scale.x * float(sprite.properties.get("scale_x", 1.0)),
                               world_scale.y * float(sprite.properties.get("scale_y", 1.0))),
                        alpha=alpha,
                        opacity=opacity,
                        tint=tuple(tint) if tint is not None else None,
                        flip_x=flip_x,
                        flip_y=flip_y,
                        origin=origin,
                        anchor=anchor,
                    )
                elif not tilemap_rendered:
                    self._draw_placeholder(renderer, world_position, world_rotation, world_scale)
            else:
                self._draw_placeholder(renderer, world_position, world_rotation, world_scale)
        else:
            self._draw_placeholder(renderer, world_position, world_rotation, world_scale)

        for child in scene.children(obj.id):
            self._draw_object(scene, child, renderer, world_position)

    def _draw_tilemap(
        self,
        component: Any,
        renderer: Renderer,
        position: Vector2,
        rotation: float,
        scale: Vector2,
    ) -> bool:
        properties = component.properties
        path = properties.get("tileset_path")
        cells = properties.get("tiles", {})
        if not path or not isinstance(cells, dict):
            return False
        tile_width = int(properties.get("tile_width", 16))
        tile_height = int(properties.get("tile_height", 16))
        if tile_width <= 0 or tile_height <= 0:
            return False
        try:
            tileset = self._assets.load_image(path)
        except Exception:
            return False
        columns = tileset.get_width() // tile_width
        rows = tileset.get_height() // tile_height
        if columns <= 0 or rows <= 0:
            return False
        rendered = False
        for cell, raw_tile_id in cells.items():
            try:
                column, row = (int(value) for value in cell.split(","))
                tile_id = int(raw_tile_id)
            except (AttributeError, TypeError, ValueError):
                continue
            if tile_id < 0 or tile_id >= columns * rows:
                continue
            atlas_x = tile_id % columns * tile_width
            atlas_y = tile_id // columns * tile_height
            cache_key = (str(path), tile_width, tile_height, tile_id)
            tile = self._tile_cache.get(cache_key)
            if tile is None:
                tile = tileset.subsurface(
                    (atlas_x, atlas_y, tile_width, tile_height)
                ).copy()
                self._tile_cache[cache_key] = tile
            local = Vector2(
                (column + 0.5) * tile_width * scale.x,
                (row + 0.5) * tile_height * scale.y,
            )
            radians = math.radians(rotation)
            center = Vector2(
                position.x + local.x * math.cos(radians) - local.y * math.sin(radians),
                position.y + local.x * math.sin(radians) + local.y * math.cos(radians),
            )
            renderer.draw_sprite(
                tile,
                center,
                rotation=rotation,
                scale=(scale.x, scale.y),
                anchor=(0.5, 0.5),
            )
            rendered = True
        return rendered

    def _find_component(self, obj: Any, type_name: str) -> Any | None:
        for component in obj.components:
            if component.type == type_name:
                return component
        return None

    def _draw_placeholder(self, renderer: Renderer, position: Vector2, rotation: float, scale: Vector2) -> None:
        half = Vector2(16 * abs(scale.x), 16 * abs(scale.y))
        renderer.draw_rect(
            position.x - half.x,
            position.y - half.y,
            max(2, round(2 * half.x)),
            max(2, round(2 * half.y)),
            (120, 160, 220),
            outline_width=1,
        )

    def _draw_selection(self, surface: pygame.Surface, renderer: Renderer, scene: SceneModel, camera: Camera2D, selected_id: str) -> None:
        obj = scene.get_object(selected_id)
        if obj is None:
            return
        position, rotation, scale = self._world_transform(scene, obj)
        size = Vector2(48 * abs(scale.x), 48 * abs(scale.y))
        with renderer.world(None):
            renderer.draw_rect(
                position.x - size.x / 2,
                position.y - size.y / 2,
                max(2, round(size.x)),
                max(2, round(size.y)),
                (234, 179, 8),
                outline_width=2,
            )

    def _world_transform(self, scene: SceneModel, obj: Any) -> tuple[Vector2, float, Vector2]:
        position = Vector2(
            float(obj.transform.position[0]),
            float(obj.transform.position[1]),
        )
        rotation = float(obj.transform.rotation)
        scale = Vector2(
            float(obj.transform.scale[0]),
            float(obj.transform.scale[1]),
        )
        current = obj
        while current.parent_id is not None:
            parent = scene.get_object(current.parent_id)
            if parent is None:
                break
            radians = math.radians(float(parent.transform.rotation))
            cosine = math.cos(radians)
            sine = math.sin(radians)
            rotated = Vector2(
                position.x * cosine - position.y * sine,
                position.x * sine + position.y * cosine,
            )
            position = Vector2(
                float(parent.transform.position[0]) + rotated.x * float(parent.transform.scale[0]),
                float(parent.transform.position[1]) + rotated.y * float(parent.transform.scale[1]),
            )
            rotation += float(parent.transform.rotation)
            scale = Vector2(
                scale.x * float(parent.transform.scale[0]),
                scale.y * float(parent.transform.scale[1]),
            )
            current = parent
        return position, rotation, scale

    def to_qimage(self, surface: pygame.Surface | None = None):
        from PySide6.QtGui import QImage

        target = surface if surface is not None else self._surface
        if target is None:
            return None
        raw = pygame.image.tostring(target, "RGBA", False)
        width, height = target.get_size()
        return QImage(raw, width, height, QImage.Format.Format_RGBA8888)