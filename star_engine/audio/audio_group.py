from __future__ import annotations

from typing import TYPE_CHECKING

from star_engine.audio.audio_settings import _validate_volume

if TYPE_CHECKING:
    from star_engine.audio.audio_manager import AudioManager
    from star_engine.audio.sound import Sound


class AudioGroup:
    """Shared sound-effect volume and mute controls."""

    def __init__(self, manager: AudioManager, name: str) -> None:
        self._manager = manager
        self.name = name
        self._volume = 1.0
        self._muted = False
        self._sounds: set[Sound] = set()

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        _validate_volume(value, "group volume")
        self._volume = float(value)
        self._manager._refresh_group(self)

    @property
    def muted(self) -> bool:
        return self._muted

    def mute(self) -> None:
        if not self._muted:
            self._muted = True
            self._manager._refresh_group(self)

    def unmute(self) -> None:
        if self._muted:
            self._muted = False
            self._manager._refresh_group(self)

    def set_muted(self, muted: bool) -> None:
        if type(muted) is not bool:
            raise TypeError("muted must be a boolean")
        self.mute() if muted else self.unmute()

    def _add(self, sound: Sound) -> None:
        self._sounds.add(sound)

    def _remove(self, sound: Sound) -> None:
        self._sounds.discard(sound)

    def __repr__(self) -> str:
        return f"AudioGroup(name={self.name!r})"
