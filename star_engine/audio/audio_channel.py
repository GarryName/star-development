from __future__ import annotations

import math
from typing import TYPE_CHECKING

from star_engine.audio.errors import AudioError
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    from star_engine.audio.audio_manager import AudioManager
    from star_engine.audio.sound import Sound


def spatial_audio(
    source_position: VectorLike,
    listener_position: VectorLike,
    max_distance: float,
) -> tuple[float, float]:
    """Return linear attenuation and stereo gains for a 2D source."""
    if type(max_distance) not in (int, float):
        raise ValueError("max_distance must be a finite positive number")
    try:
        distance_limit = float(max_distance)
    except OverflowError as exc:
        raise ValueError("max_distance must be a finite positive number") from exc
    if not math.isfinite(distance_limit) or distance_limit <= 0:
        raise ValueError("max_distance must be a finite positive number")
    source = Vector2.coerce(source_position, "source_position")
    listener = Vector2.coerce(listener_position, "listener_position")
    dx = source.x - listener.x
    dy = source.y - listener.y
    distance = math.hypot(dx, dy)
    attenuation = max(0.0, 1.0 - distance / distance_limit)
    pan = max(-1.0, min(1.0, dx / distance_limit))
    left = attenuation * (1.0 - max(0.0, pan))
    right = attenuation * (1.0 + min(0.0, pan))
    return attenuation, (left, right)


class AudioChannel:
    """STAR-owned handle for a mixer channel; the Pygame channel stays private."""

    def __init__(self, manager: AudioManager, index: int, native_channel) -> None:
        self._manager = manager
        self.index = index
        self._native = native_channel
        self._sound: Sound | None = None
        self._priority = -1
        self._base_volume = 1.0
        self._spatial_gains = (1.0, 1.0)
        self._source_position: VectorLike | None = None
        self._max_distance: float | None = None
        self._prevent_overlap = False
        self._last_busy = False

    @property
    def priority(self) -> int:
        return self._priority

    @property
    def sound(self) -> Sound | None:
        return self._sound

    @property
    def is_playing(self) -> bool:
        if not self._manager.initialized:
            return False
        return self._native.get_busy()

    def play(
        self,
        sound: Sound,
        *,
        loops: int = 0,
        maxtime: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
        priority: int = 0,
        position: VectorLike | None = None,
        max_distance: float = 1000.0,
        prevent_overlap: bool = False,
    ) -> AudioChannel:
        self._manager._ensure_sound(sound)
        self._manager._validate_play_options(loops, maxtime, fade_ms, volume, priority)
        if type(prevent_overlap) is not bool:
            raise TypeError("prevent_overlap must be a boolean")
        if prevent_overlap and self._manager.is_sound_playing(sound):
            return self
        if self._sound is not None and self.is_playing:
            self.stop()
        self._sound = sound
        self._priority = priority
        self._base_volume = float(volume)
        self._source_position = position
        self._max_distance = max_distance if position is not None else None
        self._prevent_overlap = prevent_overlap
        self._spatial_gains = self._calculate_spatial_gains(position, max_distance)
        self._native.set_volume(*self._effective_stereo_volume())
        try:
            self._native.play(sound._resource, loops=loops, maxtime=maxtime, fade_ms=fade_ms)
        except Exception as exc:
            self._reset()
            if isinstance(exc, self._manager._pygame.error):
                raise AudioError(f"Could not play sound {sound.path}: {exc}") from exc
            raise
        self._last_busy = True
        self._manager._emit("sound_started", resource=sound.path, channel=self.index)
        return self

    def stop(self) -> None:
        previous = self._sound
        try:
            if self._native.get_busy():
                self._native.stop()
        except self._manager._pygame.error as exc:
            raise AudioError(f"Could not stop audio channel {self.index}: {exc}") from exc
        finally:
            self._reset()
        if previous is not None:
            self._manager._emit("sound_stopped", resource=previous.path, channel=self.index)

    def fadeout(self, milliseconds: int) -> None:
        if type(milliseconds) is not int or milliseconds < 0:
            raise ValueError("fade duration must be a non-negative integer number of milliseconds")
        if self.is_playing:
            try:
                self._native.fadeout(milliseconds)
            except self._manager._pygame.error as exc:
                raise AudioError(f"Could not fade audio channel {self.index}: {exc}") from exc

    def set_position(
        self,
        source_position: VectorLike,
        listener_position: VectorLike,
        max_distance: float,
    ) -> None:
        self._source_position = Vector2.coerce(source_position, "source_position")
        self._max_distance = max_distance
        self._spatial_gains = self._calculate_spatial_gains_from(
            self._source_position, listener_position, max_distance
        )
        self._apply_volume()

    def _calculate_spatial_gains(
        self, position: VectorLike | None, max_distance: float
    ) -> tuple[float, float]:
        if position is None:
            return (1.0, 1.0)
        listener = self._manager.listener_position
        return self._calculate_spatial_gains_from(position, listener, max_distance)

    @staticmethod
    def _calculate_spatial_gains_from(
        position: VectorLike, listener_position: VectorLike, max_distance: float
    ) -> tuple[float, float]:
        _, gains = spatial_audio(position, listener_position, max_distance)
        return gains

    def _apply_volume(self) -> None:
        if self._sound is not None and self.is_playing:
            self._native.set_volume(*self._effective_stereo_volume())

    def _effective_stereo_volume(self) -> tuple[float, float]:
        if self._sound is None:
            return (0.0, 0.0)
        value = self._manager._effective_sound_volume(self._sound) * self._base_volume
        return (
            min(1.0, value * self._spatial_gains[0]),
            min(1.0, value * self._spatial_gains[1]),
        )

    def _reset(self) -> None:
        self._sound = None
        self._priority = -1
        self._base_volume = 1.0
        self._spatial_gains = (1.0, 1.0)
        self._source_position = None
        self._max_distance = None
        self._prevent_overlap = False
        self._last_busy = False

    def _poll(self) -> None:
        busy = self._native.get_busy()
        if self._last_busy and not busy and self._sound is not None:
            sound = self._sound
            self._reset()
            self._manager._emit("sound_finished", resource=sound.path, channel=self.index)
        else:
            self._last_busy = busy
