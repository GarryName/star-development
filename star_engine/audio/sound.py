from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from star_engine.audio.audio_settings import _validate_volume
from star_engine.audio.errors import AudioError
from star_engine.scene.transform import VectorLike

if TYPE_CHECKING:
    from star_engine.audio.audio_channel import AudioChannel
    from star_engine.audio.audio_group import AudioGroup
    from star_engine.audio.audio_manager import AudioManager


class Sound:
    """Cached short or reusable sound effect loaded by an AudioManager."""

    def __init__(self, manager: AudioManager, path: Path, resource) -> None:
        self._manager = manager
        self._path = path
        self._resource = resource
        self._volume = 1.0
        self._group: AudioGroup | None = None
        self._prevent_overlap = False

    @property
    def path(self) -> Path:
        return self._path

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        _validate_volume(value, "sound volume")
        self._volume = float(value)
        self._manager._refresh_sound(self)

    @property
    def group(self) -> AudioGroup | None:
        return self._group

    @group.setter
    def group(self, value: AudioGroup | None) -> None:
        if value is not None and not self._manager.owns_group(value):
            raise AudioError("Sound group belongs to a different AudioManager")
        if self._group is value:
            return
        if self._group is not None:
            self._group._remove(self)
        self._group = value
        if value is not None:
            value._add(self)
        self._manager._refresh_sound(self)

    @property
    def prevent_overlap(self) -> bool:
        return self._prevent_overlap

    @prevent_overlap.setter
    def prevent_overlap(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("prevent_overlap must be a boolean")
        self._prevent_overlap = value

    @property
    def duration(self) -> float:
        self._manager._ensure_sound(self)
        return float(self._resource.get_length())

    @property
    def is_playing(self) -> bool:
        self._manager._ensure_sound(self)
        return self._manager.is_sound_playing(self)

    def play(
        self,
        *,
        loops: int = 0,
        maxtime: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
        priority: int = 0,
        position: VectorLike | None = None,
        max_distance: float = 1000.0,
        prevent_overlap: bool | None = None,
    ) -> AudioChannel | None:
        return self._manager.play_sound(
            self,
            loops=loops,
            maxtime=maxtime,
            fade_ms=fade_ms,
            volume=volume,
            priority=priority,
            position=position,
            max_distance=max_distance,
            prevent_overlap=self.prevent_overlap if prevent_overlap is None else prevent_overlap,
        )

    def stop(self) -> None:
        self._manager.stop_sound(self)

    def unload(self) -> bool:
        return self._manager.unload_sound(self)

    def __repr__(self) -> str:
        return f"Sound(path={str(self.path)!r})"
