from __future__ import annotations

import math
from collections.abc import Mapping

import pygame

from star_engine.graphics.renderer import Renderer
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.component import Component
from star_engine.scene.transform import Vector2


class TileMapComponent(Component):
    """Render a grid of indexed tiles cut from a project tileset image."""

    def __init__(
        self,
        assets: AssetManager,
        tileset_path: str,
        *,
        tile_size: tuple[int, int] = (16, 16),
        tiles: Mapping[tuple[int, int], int] | None = None,
    ) -> None:
        super().__init__()
        if not isinstance(assets, AssetManager):
            raise TypeError("assets must be an AssetManager")
        if not isinstance(tileset_path, str) or not tileset_path.strip():
            raise ValueError("tileset_path must be a non-empty project asset path")
        self._validate_tile_size(tile_size)
        self.assets = assets
        self._tileset_path = tileset_path
        self._tile_size = (int(tile_size[0]), int(tile_size[1]))
        self._tiles: dict[tuple[int, int], int] = {}
        self._tileset: pygame.Surface | None = None
        self._tile_surfaces: dict[int, pygame.Surface] = {}
        for cell, tile_id in (tiles or {}).items():
            if not isinstance(cell, tuple) or len(cell) != 2 or any(type(v) is not int for v in cell):
                raise TypeError("tile cell coordinates must be a pair of integers")
            self.set_tile(cell[0], cell[1], tile_id)

    @property
    def tiles(self) -> dict[tuple[int, int], int]:
        return dict(self._tiles)

    @property
    def tileset_path(self) -> str:
        return self._tileset_path

    @tileset_path.setter
    def tileset_path(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("tileset_path must be a non-empty project asset path")
        self._tileset_path = value
        self._tileset = None
        self._tile_surfaces.clear()

    @property
    def tile_size(self) -> tuple[int, int]:
        return self._tile_size

    @tile_size.setter
    def tile_size(self, value: tuple[int, int]) -> None:
        self._validate_tile_size(value)
        self._tile_size = (int(value[0]), int(value[1]))
        self._tile_surfaces.clear()

    def set_tile(self, column: int, row: int, tile_id: int) -> None:
        if type(column) is not int or type(row) is not int:
            raise TypeError("tile coordinates must be integers")
        if type(tile_id) is not int or tile_id < 0:
            raise ValueError("tile_id must be a non-negative integer")
        self._tiles[(column, row)] = tile_id

    def get_tile(self, column: int, row: int) -> int | None:
        return self._tiles.get((column, row))

    def remove_tile(self, column: int, row: int) -> bool:
        return self._tiles.pop((column, row), None) is not None

    def clear(self) -> None:
        self._tiles.clear()

    def on_render(self, renderer: Renderer) -> None:
        if not self._tiles:
            return
        if self._tileset is None:
            self._tileset = self.assets.load_image(self.tileset_path)
        transform = self.game_object.transform
        tile_width, tile_height = self.tile_size
        columns = self._tileset.get_width() // tile_width
        rows = self._tileset.get_height() // tile_height
        if columns < 1 or rows < 1:
            raise ValueError("tileset image is smaller than the configured tile size")

        for (column, row), tile_id in self._tiles.items():
            if tile_id >= columns * rows:
                raise ValueError(
                    f"tile id {tile_id} is outside the {columns}x{rows} tileset"
                )
            tile = self._tile_surfaces.get(tile_id)
            if tile is None:
                atlas_x = (tile_id % columns) * tile_width
                atlas_y = (tile_id // columns) * tile_height
                tile = self._tileset.subsurface(
                    (atlas_x, atlas_y, tile_width, tile_height)
                ).copy()
                self._tile_surfaces[tile_id] = tile

            local_center = Vector2(
                (column + 0.5) * tile_width,
                (row + 0.5) * tile_height,
            )
            world_position = transform.transform_point(local_center)
            if renderer.camera is not None:
                radius = math.hypot(
                    tile_width * transform.world_scale.x,
                    tile_height * transform.world_scale.y,
                ) / 2
                world_bounds = pygame.Rect(
                    round(world_position.x - radius),
                    round(world_position.y - radius),
                    max(1, round(radius * 2)),
                    max(1, round(radius * 2)),
                )
                if not renderer.world_rect_visible(world_bounds):
                    continue
            renderer.draw_sprite(
                tile,
                world_position,
                rotation=transform.world_rotation,
                scale=(transform.world_scale.x, transform.world_scale.y),
                anchor=(0.5, 0.5),
            )

    @staticmethod
    def _validate_tile_size(tile_size: tuple[int, int]) -> None:
        if (
            not isinstance(tile_size, tuple)
            or len(tile_size) != 2
            or any(type(value) is not int or value <= 0 for value in tile_size)
        ):
            raise ValueError("tile_size must be a pair of positive integers")
