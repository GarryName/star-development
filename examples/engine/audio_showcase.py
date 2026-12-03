"""Interactive showcase for STAR Engine audio playback and positional sound."""

from pathlib import Path

from star_engine import (
    AudioListener,
    AudioSettings,
    AudioSource,
    Component,
    Engine,
    EngineSettings,
    TextRenderer,
)
from star_engine.graphics.renderer import Renderer


class ShowcaseControls(Component):
    def __init__(self, engine: Engine, sources: tuple[AudioSource, ...]) -> None:
        super().__init__()
        self.engine = engine
        self.sources = sources
        self.current_music = 0
        self.muted = False
        self.previous_master_volume = 1.0
        self._tracks = ()
        self._group = None

    def on_start(self) -> None:
        self._tracks = (
            self.engine.audio.load_music("ambient_loop.wav"),
            self.engine.audio.load_music("ambient_alt.wav"),
        )
        self._group = self.engine.audio.create_group("showcase-effects")
        for source in self.sources:
            if isinstance(source.sound, str):
                sound = self.engine.audio.load_sound(source.sound)
                sound.group = self._group
        self._tracks[0].play(loops=-1, fade_ms=700)
        self.engine.audio.subscribe("sound_started", self._on_audio_event)
        self.engine.audio.subscribe("music_started", self._on_audio_event)

    def on_destroy(self) -> None:
        self.engine.audio.unsubscribe("sound_started", self._on_audio_event)
        self.engine.audio.unsubscribe("music_started", self._on_audio_event)

    def on_update(self, delta_time: float) -> None:
        input_manager = self.engine.input
        if input_manager.was_action_pressed("effect_tone"):
            self.sources[0].play()
        if input_manager.was_action_pressed("effect_chime"):
            self.sources[1].play()
        if input_manager.was_action_pressed("positional_pulse"):
            self.sources[2].play()
        if input_manager.was_action_pressed("music_transition"):
            self.current_music = 1 - self.current_music
            self.engine.audio.transition_music(
                self._tracks[self.current_music],
                fade_ms=650,
                fade_in_ms=650,
            )
        if input_manager.was_action_pressed("music_fade"):
            if self.engine.audio.current_music is None:
                self._tracks[self.current_music].play(loops=-1, fade_ms=650)
            else:
                self.engine.audio.current_music.fadeout(650)
        if input_manager.was_action_pressed("mute"):
            self.muted = not self.muted
            if self.muted:
                self.previous_master_volume = self.engine.audio.master_volume
                self.engine.audio.master_volume = 0
            else:
                self.engine.audio.master_volume = self.previous_master_volume
        if input_manager.was_action_pressed("effects_mute"):
            self._group.set_muted(not self._group.muted)
        if input_manager.is_action_down("volume_up"):
            self.engine.audio.master_volume = min(
                1.0, self.engine.audio.master_volume + delta_time * 0.5
            )
        if input_manager.is_action_down("volume_down"):
            self.engine.audio.master_volume = max(
                0.0, self.engine.audio.master_volume - delta_time * 0.5
            )

    @staticmethod
    def _on_audio_event(event) -> None:
        print(f"Audio event: {event.kind} {event.resource or ''}")


class MouseListener(Component):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine

    def on_update(self, delta_time: float) -> None:
        self.game_object.transform.position = self.engine.input.mouse_position


def main(*, max_frames: int | None = None) -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(
            title="STAR Engine - Audio Showcase",
            width=960,
            height=640,
            audio=AudioSettings(mixer_channels=12, auto_initialize=True),
        ),
        project_root=project_root,
        asset_directory="examples/engine/audio_assets",
    ) as engine:
        bindings = {
            "effect_tone": "1",
            "effect_chime": "2",
            "positional_pulse": "3",
            "music_transition": "t",
            "music_fade": "f",
            "mute": "m",
            "effects_mute": "g",
            "volume_up": "up",
            "volume_down": "down",
        }
        for action, key in bindings.items():
            engine.input.bind_action(action, key)

        scene = engine.scene_manager.create_scene("audio-showcase")
        listener = scene.create_object("listener")
        listener.transform.position = (480, 320)
        listener.add_component(AudioListener(engine.audio))
        listener.add_component(MouseListener(engine))

        tone = scene.create_object("tone-source")
        tone.transform.position = (260, 240)
        tone_source = tone.add_component(AudioSource(engine.audio, "tone.wav", priority=3))

        chime = scene.create_object("chime-source")
        chime.transform.position = (700, 240)
        chime_source = chime.add_component(AudioSource(engine.audio, "chime.wav", priority=4))

        pulse = scene.create_object("positional-source")
        pulse.transform.position = (480, 470)
        pulse_source = pulse.add_component(
            AudioSource(
                engine.audio,
                "pulse.wav",
                spatial=True,
                max_distance=600,
                priority=5,
            )
        )

        controls = scene.create_object("audio-controls")
        controls.add_component(
            ShowcaseControls(engine, (tone_source, chime_source, pulse_source))
        )
        engine.scene_manager.load_scene(scene)
        text = TextRenderer(engine.renderer)

        def draw_overlay(renderer: Renderer) -> None:
            renderer.draw_rect(8, 8, 650, 200, (8, 14, 24, 225))
            text.draw_text("STAR Engine audio showcase", 20, 16, size=23)
            text.draw_text("1 Tone  2 Chime  3 Positional pulse", 20, 52, size=16)
            text.draw_text("T: transition music  F: fade music in/out  M: mute all", 20, 82, size=15)
            text.draw_text("G: mute effects group  Up/Down: master volume", 20, 110, size=15)
            text.draw_text(
                f"Master {engine.audio.master_volume:.0%} | "
                f"Music {'playing' if engine.audio.music_playing else 'stopped/transitioning'} | "
                f"Effects {'muted' if controls.get_component(ShowcaseControls)._group.muted else 'on'}",
                20,
                140,
                size=14,
            )
            text.draw_text("Move the mouse to move the positional audio listener.", 20, 168, size=14)

        print(
            "Audio showcase: 1/2 play effects, 3 positional pulse, T music transition, "
            "F music fade, M master mute, G effects mute, Up/Down volume."
        )
        engine.run(draw=draw_overlay, max_frames=max_frames)


if __name__ == "__main__":
    main()
