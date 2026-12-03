from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from star_engine.audio.audio_settings import _validate_volume
from star_engine.audio.errors import AudioError

if TYPE_CHECKING:
    from star_engine.audio.audio_manager import AudioManager


class Music:
    """Path-backed streaming music handle; track samples are not cached in RAM."""

    def __init__(self, manager: AudioManager, path: Path) -> None:
        self._manager = manager
        self._path = path
        self._volume = 1.0

    @property
    def path(self) -> Path:
        return self._path

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        _validate_volume(value, "music volume")
        self._volume = float(value)
        if self._manager.current_music is self:
            self._manager._apply_music_volume()

    @property
    def is_playing(self) -> bool:
        return self._manager.current_music is self and self._manager.music_playing

    @property
    def is_paused(self) -> bool:
        return self._manager.current_music is self and self._manager.music_paused

    def play(self, *, loops: int = -1, fade_ms: int = 0, start: float = 0.0) -> None:
        self._manager.play_music(self, loops=loops, fade_ms=fade_ms, start=start)

    def stop(self, *, fade_ms: int = 0) -> None:
        if self._manager.current_music is self:
            self._manager.stop_music(fade_ms=fade_ms)

    def pause(self) -> None:
        if self._manager.current_music is self:
            self._manager.pause_music()
        else:
            raise AudioError("Cannot pause music that is not the active track")

    def resume(self) -> None:
        if self._manager.current_music is self:
            self._manager.resume_music()
        else:
            raise AudioError("Cannot resume music that is not the active track")

    def fadeout(self, milliseconds: int) -> None:
        if self._manager.current_music is self:
            self._manager.fadeout_music(milliseconds)

    def unload(self) -> bool:
        return self._manager.unload_music(self)

    def __repr__(self) -> str:
        return f"Music(path={str(self.path)!r})"
