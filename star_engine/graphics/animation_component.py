from __future__ import annotations

from star_engine.errors import EngineError
from star_engine.graphics.animation import AnimationPlayer
from star_engine.graphics.sprite import SpriteComponent
from star_engine.scene.component import Component


class AnimationComponent(Component):
    """Advances an AnimationPlayer and assigns its frames to a SpriteComponent."""

    def __init__(self, player: AnimationPlayer) -> None:
        super().__init__()
        if not isinstance(player, AnimationPlayer):
            raise TypeError("player must be an AnimationPlayer")
        self.player = player
        self._sprite: SpriteComponent | None = None
        self._last_frame_surface = None

    def on_start(self) -> None:
        self._sprite = self.game_object.get_component(SpriteComponent)
        if self._sprite is None:
            raise EngineError(
                "AnimationComponent requires a SpriteComponent on the same game object"
            )
        self._apply_current_frame()

    def on_update(self, delta_time: float) -> None:
        self.player.update(delta_time)
        if self.player.current_frame is not self._last_frame_surface:
            self._apply_current_frame()

    def _apply_current_frame(self) -> None:
        if self._sprite is None:
            return
        frame = self.player.current_frame
        if frame is not None:
            self._sprite.set_image(frame)
            self._last_frame_surface = frame
