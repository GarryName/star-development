from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from star_engine.audio.audio_channel import AudioChannel
from star_engine.audio.audio_settings import _validate_volume
from star_engine.audio.audio_group import AudioGroup
from star_engine.audio.audio_manager import AudioManager
from star_engine.audio.sound import Sound
from star_engine.scene.component import Component

if TYPE_CHECKING:
    from star_engine.scene.transform import VectorLike


class AudioListener(Component):
    """Updates the audio manager's 2D listener position from a game object."""

    def __init__(self, audio: AudioManager) -> None:
        super().__init__()
        if not isinstance(audio, AudioManager):
            raise TypeError("audio must be an AudioManager")
        self.audio = audio

    def on_start(self) -> None:
        self._sync_position()

    def on_update(self, delta_time: float) -> None:
        self._sync_position()

    def _sync_position(self) -> None:
        self.audio.listener_position = self.game_object.transform.world_position


class AudioSource(Component):
    """Plays and spatially updates one sound from a game object's transform."""

    def __init__(
        self,
        audio: AudioManager,
        sound: Sound | str | Path,
        *,
        play_on_start: bool = False,
        loop: bool = False,
        volume: float = 1.0,
        group: AudioGroup | str | None = None,
        spatial: bool = False,
        max_distance: float = 1000.0,
        priority: int = 0,
        stop_on_destroy: bool = True,
        stop_on_scene_unload: bool = True,
    ) -> None:
        super().__init__()
        if not isinstance(audio, AudioManager):
            raise TypeError("audio must be an AudioManager")
        if not isinstance(sound, (Sound, str, Path)):
            raise TypeError("sound must be a Sound or relative asset path")
        if isinstance(sound, Sound):
            audio._ensure_sound(sound)
        if type(play_on_start) is not bool or type(loop) is not bool:
            raise TypeError("play_on_start and loop must be booleans")
        if type(spatial) is not bool or type(stop_on_destroy) is not bool:
            raise TypeError("spatial and stop_on_destroy must be booleans")
        if type(stop_on_scene_unload) is not bool:
            raise TypeError("stop_on_scene_unload must be a boolean")
        _validate_volume(volume, "audio source volume")
        audio._validate_max_distance(max_distance)
        if type(priority) is not int:
            raise TypeError("priority must be an integer")
        if group is not None and not isinstance(group, (AudioGroup, str)):
            raise TypeError("group must be an AudioGroup, group name, or None")
        if isinstance(group, str) and not group.strip():
            raise ValueError("group name must be a non-empty string")
        if isinstance(group, AudioGroup) and not audio.owns_group(group):
            raise ValueError("group must belong to the provided AudioManager")
        self.audio = audio
        self.sound = sound
        self.play_on_start = play_on_start
        self.loop = loop
        self.volume = volume
        self.group = group
        self.spatial = spatial
        self.max_distance = max_distance
        self.priority = priority
        self.stop_on_destroy = stop_on_destroy
        self.stop_on_scene_unload = stop_on_scene_unload
        self.channel: AudioChannel | None = None

    def on_start(self) -> None:
        if self.play_on_start:
            self.play()

    def on_update(self, delta_time: float) -> None:
        if self.spatial and self.channel is not None and self.channel.is_playing:
            self.channel.set_position(
                self.game_object.transform.world_position,
                self.audio.listener_position,
                self.max_distance,
            )

    def on_scene_load(self) -> None:
        if self.play_on_start and (self.channel is None or not self.channel.is_playing):
            self.play()

    def on_scene_unload(self) -> None:
        if self.stop_on_scene_unload:
            self.stop()

    def on_destroy(self) -> None:
        if self.stop_on_destroy and self.channel is not None:
            self.channel.stop()
        self.channel = None

    def play(self, *, restart: bool = True) -> AudioChannel | None:
        if type(restart) is not bool:
            raise TypeError("restart must be a boolean")
        if not restart and self.channel is not None and self.channel.is_playing:
            return self.channel
        sound = self.audio.load_sound(self.sound) if isinstance(self.sound, (str, Path)) else self.sound
        if self.group is not None:
            selected_group = (
                self.audio.create_group(self.group)
                if isinstance(self.group, str)
                else self.group
            )
            sound.group = selected_group
        self.channel = self.audio.play_sound(
            sound,
            loops=-1 if self.loop else 0,
            volume=self.volume,
            priority=self.priority,
            position=self.game_object.transform.world_position if self.spatial else None,
            max_distance=self.max_distance,
        )
        return self.channel

    def stop(self, *, fade_ms: int = 0) -> None:
        if self.channel is not None:
            if fade_ms:
                self.channel.fadeout(fade_ms)
            else:
                self.channel.stop()
            self.channel = None
