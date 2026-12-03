from __future__ import annotations

import math


class RenderLayer:
    """Mutable scene render-layer configuration."""

    def __init__(
        self,
        identifier: str,
        order: int,
        *,
        visible: bool = True,
        enabled: bool = True,
        opacity: int | float = 1.0,
    ) -> None:
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("Render layer identifier must be a non-empty string")
        if type(order) is not int:
            raise TypeError("Render layer order must be an integer")
        if type(visible) is not bool or type(enabled) is not bool:
            raise TypeError("Render layer visibility and enabled state must be booleans")
        self._identifier = identifier
        self._order = order
        self._visible = visible
        self._enabled = enabled
        self.opacity = opacity

    @property
    def identifier(self) -> str:
        return self._identifier

    @property
    def order(self) -> int:
        return self._order

    @order.setter
    def order(self, value: int) -> None:
        if type(value) is not int:
            raise TypeError("Render layer order must be an integer")
        self._order = value

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("Layer visibility must be a boolean")
        self._visible = value

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("Layer enabled state must be a boolean")
        self._enabled = value

    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: int | float) -> None:
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError("Layer opacity must be a finite number from 0 to 1")
        self._opacity = float(value)

    @property
    def active(self) -> bool:
        return self.enabled and self.visible and self.opacity > 0
