from __future__ import annotations

from pathlib import Path

import pygame

from star_engine.resources.asset_manager import AssetManager


class SpriteSheet:
    """Cached, zero-copy frame views over an AssetManager-loaded image."""

    def __init__(
        self,
        assets: AssetManager,
        image_path: str | Path,
        frame_width: int,
        frame_height: int,
        *,
        columns: int | None = None,
        rows: int | None = None,
    ) -> None:
        if not isinstance(assets, AssetManager):
            raise TypeError("assets must be an AssetManager")
        if type(frame_width) is not int or frame_width <= 0:
            raise ValueError("frame_width must be a positive integer")
        if type(frame_height) is not int or frame_height <= 0:
            raise ValueError("frame_height must be a positive integer")

        self.assets = assets
        self.image_path = image_path
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.image = assets.load_image(image_path)
        available_columns = self.image.get_width() // frame_width
        available_rows = self.image.get_height() // frame_height
        self.columns = self._grid_size(columns, available_columns, "columns")
        self.rows = self._grid_size(rows, available_rows, "rows")
        if self.columns * frame_width > self.image.get_width():
            raise ValueError("columns and frame_width exceed the sprite sheet width")
        if self.rows * frame_height > self.image.get_height():
            raise ValueError("rows and frame_height exceed the sprite sheet height")
        self._frames: dict[tuple[int, int], pygame.Surface] = {}

    @property
    def frame_count(self) -> int:
        return self.columns * self.rows

    @property
    def cached_frame_count(self) -> int:
        return len(self._frames)

    def get_frame(self, column: int, row: int) -> pygame.Surface:
        if type(column) is not int or type(row) is not int:
            raise TypeError("Sprite frame column and row must be integers")
        if not 0 <= column < self.columns or not 0 <= row < self.rows:
            raise IndexError(
                f"Sprite frame ({column}, {row}) is outside "
                f"{self.columns} columns by {self.rows} rows"
            )
        key = (column, row)
        frame = self._frames.get(key)
        if frame is None:
            rectangle = pygame.Rect(
                column * self.frame_width,
                row * self.frame_height,
                self.frame_width,
                self.frame_height,
            )
            frame = self.image.subsurface(rectangle)
            self._frames[key] = frame
        return frame

    def get_frame_by_index(self, index: int) -> pygame.Surface:
        if type(index) is not int:
            raise TypeError("Sprite frame index must be an integer")
        if not 0 <= index < self.frame_count:
            raise IndexError(f"Sprite frame index {index} is outside 0..{self.frame_count - 1}")
        return self.get_frame(index % self.columns, index // self.columns)

    @staticmethod
    def _grid_size(value: int | None, available: int, name: str) -> int:
        if value is None:
            if available < 1:
                raise ValueError(f"Sprite sheet has no complete frames across {name}")
            return available
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
        if value > available:
            raise ValueError(f"{name} exceeds the sprite sheet dimensions")
        return value
