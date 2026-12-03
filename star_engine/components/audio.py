from __future__ import annotations

from pathlib import Path

from star_engine.audio.audio_manager import AudioManager
from star_engine.audio.music import Music
from star_engine.audio.audio_source import AudioSource
from star_engine.errors import EngineError
from star_engine.input.input_manager import InputManager
from star_engine.physics.events import CollisionEvent, CollisionPhase
from star_engine.scene.component import Component


def _phase(value: CollisionPhase | str) -> CollisionPhase:
    try:
        return value if isinstance(value, CollisionPhase) else CollisionPhase(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Unknown collision phase {value!r}") from exc


class AudioOnAction(Component):
    """Play a sound asset when a mapped input action is pressed."""

    def __init__(
        self,
        audio: AudioManager,
        input_manager: InputManager,
        action: str,
        sound: str | Path,
        *,
        volume: float = 1,
        spatial: bool = False,
        max_distance: float = 1000,
    ) -> None:
        super().__init__()
        if not isinstance(audio, AudioManager):
            raise TypeError("audio must be an AudioManager")
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if not isinstance(sound, (str, Path)) or not str(sound).strip():
            raise ValueError("sound must be a non-empty asset path")
        if type(spatial) is not bool:
            raise TypeError("spatial must be a boolean")
        self.audio = audio
        self.input = input_manager
        self.action = action.strip()
        self.sound = sound
        self.volume = volume
        self.spatial = spatial
        self.max_distance = max_distance

    def on_update(self, delta_time: float) -> None:
        if self.input.was_action_pressed(self.action):
            position = self.game_object.transform.world_position if self.spatial else None
            self.audio.play_sound(
                self.sound,
                volume=self.volume,
                position=position,
                max_distance=self.max_distance,
            )


class AudioOnCollision(Component):
    """Play a sound at this object's position for a selected physics event phase."""

    def __init__(
        self,
        audio: AudioManager,
        sound: str | Path,
        *,
        phase: CollisionPhase | str = CollisionPhase.BEGIN,
        volume: float = 1,
        max_distance: float = 1000,
    ) -> None:
        super().__init__()
        if not isinstance(audio, AudioManager):
            raise TypeError("audio must be an AudioManager")
        if not isinstance(sound, (str, Path)) or not str(sound).strip():
            raise ValueError("sound must be a non-empty asset path")
        self.audio = audio
        self.sound = sound
        self.phase = _phase(phase)
        self.volume = volume
        self.max_distance = max_distance
        self._token: int | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            raise EngineError("AudioOnCollision must belong to a scene")
        self._token = scene.physics_world.subscribe(self.phase, self._play)

    def _play(self, event: CollisionEvent) -> None:
        if (
            not self.enabled
            or self._game_object is None
            or self.game_object.id not in (event.object_a_id, event.object_b_id)
        ):
            return
        self.audio.play_sound(
            self.sound,
            volume=self.volume,
            position=self.game_object.transform.world_position,
            max_distance=self.max_distance,
        )

    def on_destroy(self) -> None:
        if self._token is not None and self._game_object is not None:
            scene = self._game_object.scene
            if scene is not None and scene.has_physics_world:
                scene.physics_world.unsubscribe(self._token)
        self._token = None


class AudioFadeOut(Component):
    """Fade out an attached AudioSource when an input action is pressed."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        fade_ms: int = 250,
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if type(fade_ms) is not int or fade_ms < 0:
            raise ValueError("fade_ms must be a non-negative integer")
        self.input = input_manager
        self.action = action.strip()
        self.fade_ms = fade_ms
        self._source: AudioSource | None = None

    def on_start(self) -> None:
        self._source = self.game_object.get_component(AudioSource)
        if self._source is None:
            raise EngineError("AudioFadeOut requires an AudioSource")

    def on_update(self, delta_time: float) -> None:
        if self._source is not None and self.input.was_action_pressed(self.action):
            if self._source.channel is not None:
                self._source.channel.fadeout(self.fade_ms)
                self._source.channel = None


class MusicPlayer(Component):
    """Own scene-scoped background music playback and its unload fade."""

    def __init__(
        self,
        audio: AudioManager,
        music: str | Path,
        *,
        loops: int = -1,
        fade_in_ms: int = 0,
        fade_out_ms: int = 250,
    ) -> None:
        super().__init__()
        if not isinstance(audio, AudioManager):
            raise TypeError("audio must be an AudioManager")
        if not isinstance(music, (str, Path)) or not str(music).strip():
            raise ValueError("music must be a non-empty asset path")
        if type(loops) is not int or loops < -1:
            raise ValueError("loops must be -1 or a non-negative integer")
        if type(fade_in_ms) is not int or fade_in_ms < 0:
            raise ValueError("fade_in_ms must be a non-negative integer")
        if type(fade_out_ms) is not int or fade_out_ms < 0:
            raise ValueError("fade_out_ms must be a non-negative integer")
        self.audio = audio
        self.music = music
        self.loops = loops
        self.fade_in_ms = fade_in_ms
        self.fade_out_ms = fade_out_ms
        self._playing = False
        self._track: Music | None = None

    def on_start(self) -> None:
        self._start()

    def on_scene_load(self) -> None:
        self._start()

    def _start(self) -> None:
        if not self._playing:
            if self._track is None:
                self._track = self.audio.load_music(self.music)
            self._track.play(loops=self.loops, fade_ms=self.fade_in_ms)
            self._playing = True

    def on_scene_unload(self) -> None:
        self.stop()

    def on_destroy(self) -> None:
        self.stop()

    def stop(self) -> None:
        if self._playing:
            if self._track is not None:
                self._track.stop(fade_ms=self.fade_out_ms)
            self._playing = False

    def pause(self) -> None:
        if self._playing and self._track is not None and self._track.is_playing:
            self._track.pause()

    def resume(self) -> None:
        if self._playing and self._track is not None and self._track.is_paused:
            self._track.resume()
