from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
import math
from pathlib import Path
import threading
import time
from typing import TYPE_CHECKING

import pygame

from star_engine.audio.audio_channel import AudioChannel
from star_engine.audio.audio_group import AudioGroup
from star_engine.audio.audio_settings import AudioSettings, _validate_volume
from star_engine.audio.errors import AudioError
from star_engine.audio.music import Music
from star_engine.audio.sound import Sound
from star_engine.errors import EngineError
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    from star_engine.resources.asset_manager import AssetManager


_MIXER_LOCK = threading.RLock()
_MIXER_USERS: set[int] = set()
_MIXER_OWNED_BY_STAR = False


@dataclass(frozen=True, slots=True)
class AudioEvent:
    kind: str
    resource: Path | None = None
    channel: int | None = None


AudioEventCallback = Callable[[AudioEvent], None]


class AudioManager:
    """Owns project-confined audio resources and a private Pygame mixer backend."""

    SUPPORTED_FORMATS = frozenset({".wav", ".ogg", ".mp3", ".flac"})

    def __init__(
        self,
        assets: AssetManager,
        settings: AudioSettings | None = None,
    ) -> None:
        if assets is None:
            raise TypeError("AudioManager requires an AssetManager")
        self.assets = assets
        self.settings = settings if settings is not None else AudioSettings()
        if not isinstance(self.settings, AudioSettings):
            raise TypeError("settings must be an AudioSettings instance")
        self._pygame = pygame
        self._initialized = False
        self._closed = False
        self._owns_mixer = False
        self._sounds: dict[Path, Sound] = {}
        self._music: dict[Path, Music] = {}
        self._groups: dict[str, AudioGroup] = {}
        self._channels: list[AudioChannel] = []
        self._master_volume = float(self.settings.master_volume)
        self._sound_volume = float(self.settings.sound_volume)
        self._music_volume = float(self.settings.music_volume)
        self._listener_position = Vector2(0, 0)
        self._current_music: Music | None = None
        self._music_paused = False
        self._music_active = False
        self._pending_music: tuple[Music, int, int, float] | None = None
        self._music_fade_due = 0.0
        self._music_stop_due: float | None = None
        self._subscribers: dict[str, list[AudioEventCallback]] = defaultdict(list)

    @property
    def initialized(self) -> bool:
        return self._initialized and self._pygame.mixer.get_init() is not None

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def channels(self) -> tuple[AudioChannel, ...]:
        self.initialize()
        return tuple(self._channels)

    @property
    def cached_sound_count(self) -> int:
        return len(self._sounds)

    @property
    def cached_music_count(self) -> int:
        return len(self._music)

    @property
    def current_music(self) -> Music | None:
        return self._current_music

    @property
    def music_playing(self) -> bool:
        if not self.initialized or not self._music_active or self._music_paused:
            return False
        return self._pygame.mixer.music.get_busy()

    @property
    def music_paused(self) -> bool:
        return self._music_paused

    @property
    def listener_position(self) -> Vector2:
        return self._listener_position

    @listener_position.setter
    def listener_position(self, value: VectorLike) -> None:
        self._listener_position = Vector2.coerce(value, "listener_position")

    @property
    def master_volume(self) -> float:
        return self._master_volume

    @master_volume.setter
    def master_volume(self, value: float) -> None:
        _validate_volume(value, "master volume")
        self._master_volume = float(value)
        self._refresh_all_volumes()

    @property
    def sound_volume(self) -> float:
        return self._sound_volume

    @sound_volume.setter
    def sound_volume(self, value: float) -> None:
        _validate_volume(value, "sound volume")
        self._sound_volume = float(value)
        self._refresh_all_volumes()

    @property
    def music_volume(self) -> float:
        return self._music_volume

    @music_volume.setter
    def music_volume(self, value: float) -> None:
        _validate_volume(value, "music volume")
        self._music_volume = float(value)
        self._apply_music_volume()

    def initialize(self) -> None:
        global _MIXER_OWNED_BY_STAR

        if self._closed:
            raise AudioError("A closed AudioManager cannot be initialized")
        if self.initialized:
            return
        with _MIXER_LOCK:
            if _MIXER_USERS and id(self) not in _MIXER_USERS:
                raise AudioError(
                    "The global Pygame mixer is already managed by another AudioManager"
                )
            existing_spec = self._pygame.mixer.get_init()
            if existing_spec is None:
                try:
                    self._pygame.mixer.init(
                        frequency=self.settings.frequency,
                        size=self.settings.sample_size,
                        channels=self.settings.output_channels,
                        buffer=self.settings.buffer_size,
                    )
                except (self._pygame.error, OSError, RuntimeError) as exc:
                    raise AudioError(f"Could not initialize the audio device: {exc}") from exc
                self._owns_mixer = True
                _MIXER_OWNED_BY_STAR = True
            else:
                frequency, sample_size, output_channels = existing_spec
                requested = (
                    self.settings.frequency,
                    self.settings.sample_size,
                    self.settings.output_channels,
                )
                if (frequency, sample_size, output_channels) != requested:
                    raise AudioError(
                        "The active Pygame mixer format does not match AudioSettings "
                        f"(active {(frequency, sample_size, output_channels)}, requested {requested})"
                    )
            try:
                self._pygame.mixer.set_num_channels(self.settings.mixer_channels)
                self._channels = [
                    AudioChannel(self, index, self._pygame.mixer.Channel(index))
                    for index in range(self.settings.mixer_channels)
                ]
            except (self._pygame.error, OSError, RuntimeError) as exc:
                if self._owns_mixer and not _MIXER_USERS:
                    self._pygame.mixer.quit()
                    self._owns_mixer = False
                    _MIXER_OWNED_BY_STAR = False
                raise AudioError(f"Could not configure audio channels: {exc}") from exc
            _MIXER_USERS.add(id(self))
            self._initialized = True

    def load_sound(self, path: str | Path) -> Sound:
        self._ensure_open()
        resolved = self._resolve_audio_path(path)
        cached = self._sounds.get(resolved)
        if cached is not None:
            return cached
        self.initialize()
        try:
            with resolved.open("rb") as source:
                resource = self._pygame.mixer.Sound(file=source)
        except (self._pygame.error, OSError, ValueError) as exc:
            raise AudioError(f"Could not load sound asset {resolved}: {exc}") from exc
        sound = Sound(self, resolved, resource)
        self._sounds[resolved] = sound
        return sound

    def load_music(self, path: str | Path) -> Music:
        self._ensure_open()
        resolved = self._resolve_audio_path(path)
        cached = self._music.get(resolved)
        if cached is None:
            cached = Music(self, resolved)
            self._music[resolved] = cached
        return cached

    def create_group(self, name: str) -> AudioGroup:
        self._ensure_open()
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Audio group name must be a non-empty string")
        existing = self._groups.get(name)
        if existing is not None:
            return existing
        group = AudioGroup(self, name)
        self._groups[name] = group
        return group

    def get_group(self, name: str) -> AudioGroup | None:
        if not isinstance(name, str):
            raise TypeError("Audio group name must be a string")
        return self._groups.get(name)

    def owns_group(self, group: AudioGroup) -> bool:
        return isinstance(group, AudioGroup) and self._groups.get(group.name) is group

    def play_sound(
        self,
        sound: Sound | str | Path,
        *,
        loops: int = 0,
        maxtime: int = 0,
        fade_ms: int = 0,
        volume: float = 1.0,
        priority: int = 0,
        channel: AudioChannel | int | None = None,
        position: VectorLike | None = None,
        max_distance: float = 1000.0,
        prevent_overlap: bool = False,
    ) -> AudioChannel | None:
        resource = self.load_sound(sound) if isinstance(sound, (str, Path)) else sound
        self._ensure_sound(resource)
        self._validate_play_options(loops, maxtime, fade_ms, volume, priority)
        if type(prevent_overlap) is not bool:
            raise TypeError("prevent_overlap must be a boolean")
        if position is not None:
            self._validate_max_distance(max_distance)
            Vector2.coerce(position, "position")
        if prevent_overlap and self.is_sound_playing(resource):
            return None
        self.initialize()
        selected = self._select_channel(priority) if channel is None else self._resolve_channel(channel)
        if selected is None:
            return None
        return selected.play(
            resource,
            loops=loops,
            maxtime=maxtime,
            fade_ms=fade_ms,
            volume=volume,
            priority=priority,
            position=position,
            max_distance=max_distance,
            prevent_overlap=False,
        )

    def stop_sound(self, sound: Sound | None = None) -> None:
        if sound is not None:
            self._ensure_sound(sound)
        errors: list[Exception] = []
        for channel in tuple(self._channels):
            if sound is None or channel.sound is sound:
                try:
                    channel.stop()
                except Exception as exc:
                    errors.append(exc)
        if errors:
            raise errors[0]

    def unload_sound(self, path: str | Path | Sound) -> bool:
        if isinstance(path, Sound):
            self._ensure_sound(path)
            resolved = path.path
        else:
            resolved = self._resolve_audio_path(path, require_exists=False)
        sound = self._sounds.get(resolved)
        if sound is None:
            return False
        stop_error: Exception | None = None
        try:
            self.stop_sound(sound)
        except Exception as exc:
            stop_error = exc
        self._sounds.pop(resolved, None)
        if sound.group is not None:
            sound.group._remove(sound)
            sound._group = None
        sound._resource = None
        if stop_error is not None:
            raise stop_error
        return True

    def unload_music(self, path: str | Path | Music) -> bool:
        if isinstance(path, Music):
            self._ensure_music(path)
            resolved = path.path
        else:
            resolved = self._resolve_audio_path(path, require_exists=False)
        music = self._music.get(resolved)
        if music is None:
            return False
        if music is self._current_music:
            raise AudioError("Stop the active music track before unloading it")
        del self._music[resolved]
        return True

    def unload_all(self) -> None:
        errors: list[Exception] = []
        for channel in tuple(self._channels):
            try:
                channel.stop()
            except Exception as exc:
                errors.append(exc)
        try:
            self.stop_music()
        except Exception as exc:
            errors.append(exc)
        for sound in self._sounds.values():
            if sound.group is not None:
                sound.group._remove(sound)
                sound._group = None
            sound._resource = None
        self._sounds.clear()
        self._music.clear()
        self._groups.clear()
        self._current_music = None
        self._music_active = False
        self._music_paused = False
        self._pending_music = None
        self._music_stop_due = None
        if errors:
            raise errors[0]

    def play_music(
        self,
        music: Music | str | Path,
        *,
        loops: int = -1,
        fade_ms: int = 0,
        start: float = 0.0,
    ) -> None:
        track = self.load_music(music) if isinstance(music, (str, Path)) else music
        self._ensure_music(track)
        self._validate_music_options(loops, fade_ms, start)
        self.initialize()
        self._pending_music = None
        self._music_stop_due = None
        try:
            self._pygame.mixer.music.load(str(track.path))
            self._pygame.mixer.music.set_volume(self._effective_music_volume(track))
            self._pygame.mixer.music.play(loops=loops, start=float(start), fade_ms=fade_ms)
        except (self._pygame.error, OSError, ValueError) as exc:
            self._current_music = None
            self._music_active = False
            try:
                self._pygame.mixer.music.unload()
            except self._pygame.error as unload_error:
                exc.add_note(f"Could not unload the failed music stream: {unload_error}")
            raise AudioError(f"Could not play music {track.path}: {exc}") from exc
        self._current_music = track
        self._music_paused = False
        self._music_active = True
        self._emit("music_started", resource=track.path)

    def transition_music(
        self,
        music: Music | str | Path,
        *,
        fade_ms: int = 500,
        fade_in_ms: int | None = None,
        loops: int = -1,
    ) -> None:
        track = self.load_music(music) if isinstance(music, (str, Path)) else music
        self._ensure_music(track)
        if type(fade_ms) is not int or fade_ms < 0:
            raise ValueError("fade_ms must be a non-negative integer")
        fade_in = fade_ms if fade_in_ms is None else fade_in_ms
        self._validate_music_options(loops, fade_in, 0.0)
        if self._current_music is None or not self.music_playing or fade_ms == 0:
            self.play_music(track, loops=loops, fade_ms=fade_in)
            return
        self.initialize()
        self._music_stop_due = None
        try:
            self._pygame.mixer.music.fadeout(fade_ms)
        except self._pygame.error as exc:
            raise AudioError(f"Could not fade out current music: {exc}") from exc
        self._pending_music = (track, loops, fade_in, 0.0)
        self._music_fade_due = time.monotonic() + fade_ms / 1000.0

    def stop_music(self, fade_ms: int = 0) -> None:
        if type(fade_ms) is not int or fade_ms < 0:
            raise ValueError("fade_ms must be a non-negative integer")
        self._pending_music = None
        self._music_stop_due = None
        if not self.initialized:
            self._current_music = None
            self._music_active = False
            self._music_paused = False
            return
        try:
            if fade_ms and not self._music_paused:
                self._pygame.mixer.music.fadeout(fade_ms)
                self._music_stop_due = time.monotonic() + fade_ms / 1000.0
                return
            else:
                self._pygame.mixer.music.stop()
                self._pygame.mixer.music.unload()
        except self._pygame.error as exc:
            raise AudioError(f"Could not stop music: {exc}") from exc
        previous = self._current_music
        self._current_music = None
        self._music_active = False
        self._music_paused = False
        if previous is not None:
            self._emit("music_stopped", resource=previous.path)

    def pause_music(self) -> None:
        if not self.initialized or self._current_music is None or not self._music_active:
            raise AudioError("There is no active music track to pause")
        try:
            self._pygame.mixer.music.pause()
        except self._pygame.error as exc:
            raise AudioError(f"Could not pause music: {exc}") from exc
        self._music_paused = True
        self._emit("music_paused", resource=self._current_music.path)

    def resume_music(self) -> None:
        if not self.initialized or self._current_music is None or not self._music_paused:
            raise AudioError("There is no paused music track to resume")
        try:
            self._pygame.mixer.music.unpause()
        except self._pygame.error as exc:
            raise AudioError(f"Could not resume music: {exc}") from exc
        self._music_paused = False
        self._emit("music_resumed", resource=self._current_music.path)

    def fadeout_music(self, milliseconds: int) -> None:
        if type(milliseconds) is not int or milliseconds < 0:
            raise ValueError("fade duration must be a non-negative integer number of milliseconds")
        if not self.initialized or not self._music_active:
            return
        if self._music_paused:
            self.stop_music()
            return
        try:
            self._pygame.mixer.music.fadeout(milliseconds)
        except self._pygame.error as exc:
            raise AudioError(f"Could not fade out music: {exc}") from exc
        self._music_stop_due = time.monotonic() + milliseconds / 1000.0

    def subscribe(self, event: str, callback: AudioEventCallback) -> None:
        self._ensure_open()
        if not isinstance(event, str) or not event.strip():
            raise ValueError("Audio event name must be a non-empty string")
        if not callable(callback):
            raise TypeError("Audio event callback must be callable")
        self._subscribers[event].append(callback)

    def unsubscribe(self, event: str, callback: AudioEventCallback) -> bool:
        if not isinstance(event, str):
            raise TypeError("Audio event name must be a string")
        callbacks = self._subscribers.get(event)
        if callbacks is None:
            return False
        try:
            callbacks.remove(callback)
        except ValueError:
            return False
        if not callbacks:
            self._subscribers.pop(event, None)
        return True

    def update(self) -> None:
        if not self.initialized:
            return
        for channel in self._channels:
            channel._poll()
        if self._music_stop_due is not None and time.monotonic() >= self._music_stop_due:
            previous = self._current_music
            self._music_stop_due = None
            try:
                self._pygame.mixer.music.unload()
            except self._pygame.error as exc:
                raise AudioError(f"Could not release stopped music: {exc}") from exc
            self._current_music = None
            self._music_active = False
            self._music_paused = False
            if previous is not None:
                self._emit("music_stopped", resource=previous.path)
        if self._pending_music is not None and time.monotonic() >= self._music_fade_due:
            track, loops, fade_in, start = self._pending_music
            self._pending_music = None
            self._music_stop_due = None
            self.play_music(track, loops=loops, fade_ms=fade_in, start=start)
        elif (
            self._music_active
            and not self._music_paused
            and self._pending_music is None
            and self._current_music is not None
            and not self._pygame.mixer.music.get_busy()
        ):
            previous = self._current_music
            self._current_music = None
            self._music_active = False
            self._emit("music_finished", resource=previous.path)

    def is_sound_playing(self, sound: Sound) -> bool:
        self._ensure_sound(sound)
        return any(channel.sound is sound and channel.is_playing for channel in self._channels)

    def close(self) -> None:
        global _MIXER_OWNED_BY_STAR

        if self._closed:
            return
        cleanup_error: Exception | None = None
        try:
            self.unload_all()
        except Exception as exc:
            cleanup_error = exc
        with _MIXER_LOCK:
            if self._initialized:
                _MIXER_USERS.discard(id(self))
                if not _MIXER_USERS:
                    if _MIXER_OWNED_BY_STAR and self._pygame.mixer.get_init() is not None:
                        try:
                            self._pygame.mixer.quit()
                        except self._pygame.error as exc:
                            cleanup_error = cleanup_error or AudioError(
                                f"Could not shut down audio: {exc}"
                            )
                    _MIXER_OWNED_BY_STAR = False
            self._channels.clear()
            self._subscribers.clear()
            self._initialized = False
            self._closed = True
        if cleanup_error is not None:
            raise cleanup_error

    def _ensure_open(self) -> None:
        if self._closed:
            raise AudioError("AudioManager is closed")

    def _resolve_audio_path(self, path: str | Path, *, require_exists: bool = True) -> Path:
        try:
            resolved = self.assets.resolve_asset_path(path, require_exists=False)
        except EngineError as exc:
            raise AudioError(f"Invalid audio asset path {str(path)!r}: {exc}") from exc
        if resolved.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise AudioError(
                f"Unsupported audio format {resolved.suffix or '<none>'!r}; "
                f"supported file extensions are {', '.join(sorted(self.SUPPORTED_FORMATS))}"
            )
        if require_exists and not resolved.is_file():
            raise AudioError(f"Audio asset does not exist or is not a file: {resolved}")
        return resolved

    def _ensure_sound(self, sound: Sound) -> None:
        self._ensure_open()
        if not isinstance(sound, Sound) or sound._manager is not self:
            raise AudioError("Sound belongs to a different AudioManager")
        if self._sounds.get(sound.path) is not sound or sound._resource is None:
            raise AudioError(f"Sound resource is not loaded: {sound.path}")

    def _ensure_music(self, music: Music) -> None:
        self._ensure_open()
        if not isinstance(music, Music) or music._manager is not self:
            raise AudioError("Music belongs to a different AudioManager")
        if self._music.get(music.path) is not music:
            raise AudioError(f"Music resource is not loaded: {music.path}")

    def _validate_play_options(
        self,
        loops: int,
        maxtime: int,
        fade_ms: int,
        volume: float,
        priority: int,
    ) -> None:
        if type(loops) is not int or loops < -1:
            raise ValueError("loops must be an integer of -1 or greater")
        if type(maxtime) is not int or maxtime < 0:
            raise ValueError("maxtime must be a non-negative integer number of milliseconds")
        if type(fade_ms) is not int or fade_ms < 0:
            raise ValueError("fade_ms must be a non-negative integer")
        _validate_volume(volume, "playback volume")
        if type(priority) is not int:
            raise TypeError("priority must be an integer")

    def _validate_music_options(self, loops: int, fade_ms: int, start: float) -> None:
        if type(loops) is not int or loops < -1:
            raise ValueError("music loops must be an integer of -1 or greater")
        if type(fade_ms) is not int or fade_ms < 0:
            raise ValueError("fade_ms must be a non-negative integer")
        if type(start) not in (int, float):
            raise ValueError("music start must be a finite non-negative number of seconds")
        try:
            start_seconds = float(start)
        except OverflowError as exc:
            raise ValueError("music start must be a finite non-negative number of seconds") from exc
        if not math.isfinite(start_seconds) or start_seconds < 0:
            raise ValueError("music start must be a finite non-negative number of seconds")

    @staticmethod
    def _validate_max_distance(max_distance: float) -> None:
        if type(max_distance) not in (int, float):
            raise ValueError("max_distance must be a finite positive number")
        try:
            distance = float(max_distance)
        except OverflowError as exc:
            raise ValueError("max_distance must be a finite positive number") from exc
        if not math.isfinite(distance) or distance <= 0:
            raise ValueError("max_distance must be a finite positive number")

    def _select_channel(self, priority: int) -> AudioChannel | None:
        for channel in self._channels:
            if not channel.is_playing:
                return channel
        lowest = min(self._channels, key=lambda item: item.priority, default=None)
        if lowest is None or priority <= lowest.priority:
            return None
        lowest.stop()
        return lowest

    def _resolve_channel(self, channel: AudioChannel | int) -> AudioChannel:
        if type(channel) is int:
            if not 0 <= channel < len(self._channels):
                raise ValueError(f"Audio channel index must be from 0 to {len(self._channels) - 1}")
            return self._channels[channel]
        if isinstance(channel, AudioChannel) and channel._manager is self:
            return channel
        raise TypeError("channel must be this manager's AudioChannel or a valid channel index")

    def _effective_sound_volume(self, sound: Sound) -> float:
        group_volume = 1.0 if sound.group is None else sound.group.volume
        if sound.group is not None and sound.group.muted:
            group_volume = 0.0
        return self._master_volume * self._sound_volume * sound.volume * group_volume

    def _effective_music_volume(self, music: Music) -> float:
        return min(1.0, self._master_volume * self._music_volume * music.volume)

    def _apply_music_volume(self) -> None:
        if self.initialized and self._current_music is not None:
            self._pygame.mixer.music.set_volume(self._effective_music_volume(self._current_music))

    def _refresh_sound(self, sound: Sound) -> None:
        for channel in self._channels:
            if channel.sound is sound:
                channel._apply_volume()

    def _refresh_group(self, group: AudioGroup) -> None:
        for sound in tuple(group._sounds):
            self._refresh_sound(sound)

    def _refresh_all_volumes(self) -> None:
        for sound in tuple(self._sounds.values()):
            self._refresh_sound(sound)
        self._apply_music_volume()

    def _emit(self, kind: str, *, resource: Path | None = None, channel: int | None = None) -> None:
        event = AudioEvent(kind, resource, channel)
        for callback in tuple(self._subscribers.get(kind, ())):
            callback(event)
