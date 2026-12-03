from __future__ import annotations

import math

import pygame

from star_engine.core.settings import Color
from star_engine.graphics.renderer import Renderer


class TextRenderer:
    """Small font cache and text drawing helper, separate from image assets."""

    def __init__(self, renderer: Renderer) -> None:
        if not isinstance(renderer, Renderer):
            raise TypeError("renderer must be a Renderer")
        self.renderer = renderer
        self._fonts: dict[tuple[str | None, int, bool, bool], pygame.font.Font] = {}

    @property
    def cached_font_count(self) -> int:
        return len(self._fonts)

    def draw_text(
        self,
        text: str,
        x: int | float,
        y: int | float,
        *,
        size: int = 20,
        color: Color = (255, 255, 255),
        font_name: str | None = None,
        bold: bool = False,
        italic: bool = False,
        antialias: bool = True,
    ) -> pygame.Rect:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if type(size) is not int or size <= 0:
            raise ValueError("Font size must be a positive integer")
        if font_name is not None and not isinstance(font_name, str):
            raise TypeError("font_name must be a string or None")
        if type(bold) is not bool or type(italic) is not bool or type(antialias) is not bool:
            raise TypeError("bold, italic, and antialias must be booleans")
        if not isinstance(color, tuple) or len(color) not in (3, 4):
            raise ValueError("Color must be an RGB or RGBA tuple")
        if any(type(channel) is not int or not 0 <= channel <= 255 for channel in color):
            raise ValueError("Color channels must be integers from 0 to 255")
        if not pygame.font.get_init():
            pygame.font.init()
        key = (font_name, size, bold, italic)
        font = self._fonts.get(key)
        if font is None:
            font = pygame.font.SysFont(font_name, size, bold=bold, italic=italic)
            self._fonts[key] = font
        image = font.render(text, antialias, color)
        return self.renderer.draw_image(image, x, y)

    def clear_cache(self) -> None:
        self._fonts.clear()
