import math
import os
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import time
import unittest
import wave
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import (
    AudioError,
    AudioListener,
    AudioSettings,
    AudioSource,
    AudioManager,
    Engine,
    EngineSettings,
    Scene,
    Vector2,
    spatial_audio,
)
from star_engine.resources.asset_manager import AssetManager
from star_engine.cli import main as engine_main


def _write_tone(path: Path, *, frequency: int = 440, seconds: float = 0.6) -> None:
    sample_rate = 22050
    frames = int(sample_rate * seconds)
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(sample_rate)
        values = bytearray()
        for index in range(frames):
            sample = int(6500 * math.sin(2 * math.pi * frequency * index / sample_rate))
            values.extend(sample.to_bytes(2, byteorder="little", signed=True))
        stream.writeframes(values)


class AudioManagerTests(unittest.TestCase):
    def setUp(self):
        pygame.mixer.quit()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)
        self.asset_root = self.project_root / "assets"
        self.asset_root.mkdir()
        self.tone_path = self.asset_root / "tone.wav"
        self.second_path = self.asset_root / "second.wav"
        _write_tone(self.tone_path)
        _write_tone(self.second_path, frequency=660)
        self.assets = AssetManager(self.project_root)
        self.settings = AudioSettings(mixer_channels=3)
        self.audio = AudioManager(self.assets, self.settings)

    def tearDown(self):
        self.audio.close()
        pygame.mixer.quit()
        self.temp_dir.cleanup()

    def test_audio_initializes_lazily_and_uses_configured_mixer(self):
        self.assertFalse(self.audio.initialized)
        self.audio.initialize()
        self.assertTrue(self.audio.initialized)
        self.assertEqual(len(self.audio.channels), 3)
        self.assertEqual(pygame.mixer.get_init(), (44100, -16, 2))

    def test_audio_initialization_failure_is_reported(self):
        with patch.object(pygame.mixer, "init", side_effect=pygame.error("device unavailable")):
            with self.assertRaisesRegex(AudioError, "Could not initialize the audio device"):
                self.audio.initialize()

    def test_sound_load_cache_playback_and_unload(self):
        first = self.audio.load_sound("tone.wav")
        second = self.audio.load_sound(Path("tone.wav"))
        self.assertIs(first, second)
        self.assertEqual(self.audio.cached_sound_count, 1)
        self.assertGreater(first.duration, 0)
        channel = first.play()
        self.assertIsNotNone(channel)
        self.assertTrue(channel.is_playing)
        self.assertTrue(first.is_playing)
        first.stop()
        self.assertFalse(channel.is_playing)
        self.assertFalse(first.is_playing)
        self.assertTrue(first.unload())
        self.assertEqual(self.audio.cached_sound_count, 0)
        with self.assertRaisesRegex(AudioError, "not loaded"):
            first.play()

    def test_project_paths_and_supported_formats_are_enforced(self):
        with self.assertRaisesRegex(AudioError, "does not exist"):
            self.audio.load_sound("missing.wav")
        outside = self.project_root / "outside.wav"
        outside.write_bytes(self.tone_path.read_bytes())
        with self.assertRaisesRegex(AudioError, "escapes"):
            self.audio.load_sound("..\\outside.wav")
        with self.assertRaisesRegex(AudioError, "Absolute"):
            self.audio.load_sound(outside)
        with self.assertRaisesRegex(AudioError, "Unsupported audio format"):
            self.audio.load_sound("tone.mid")

    def test_corrupted_audio_is_reported(self):
        broken = self.asset_root / "broken.wav"
        broken.write_bytes(b"not a wav")
        with self.assertRaisesRegex(AudioError, "Could not load sound asset"):
            self.audio.load_sound("broken.wav")
        music = self.audio.load_music("broken.wav")
        with self.assertRaisesRegex(AudioError, "Could not play music"):
            music.play()

    def test_channels_support_concurrent_playback_and_priority_reuse(self):
        self.settings = AudioSettings(mixer_channels=2)
        self.audio.close()
        self.audio = AudioManager(self.assets, self.settings)
        one = self.audio.load_sound("tone.wav")
        two = self.audio.load_sound("second.wav")
        low = one.play(loops=-1, priority=1)
        high = two.play(loops=-1, priority=5)
        self.assertNotEqual(low.index, high.index)
        self.assertIsNone(one.play(priority=1))
        replacement = one.play(loops=-1, priority=8)
        self.assertIs(replacement, low)
        self.assertIs(replacement.sound, one)
        self.assertTrue(high.is_playing)
        self.assertTrue(replacement.is_playing)

    def test_explicit_channel_and_overlap_prevention(self):
        sound = self.audio.load_sound("tone.wav")
        channel = self.audio.play_sound(sound, loops=-1, channel=1, prevent_overlap=True)
        self.assertEqual(channel.index, 1)
        self.assertIsNone(sound.play(prevent_overlap=True))
        with self.assertRaisesRegex(ValueError, "channel index"):
            self.audio.play_sound(sound, channel=9)

    def test_volume_layers_groups_mute_and_unmute(self):
        sound = self.audio.load_sound("tone.wav")
        group = self.audio.create_group("effects")
        sound.group = group
        sound.volume = 0.5
        group.volume = 0.4
        channel = sound.play(loops=-1, volume=0.5)
        expected = 0.5 * 0.5 * 0.4
        self.assertAlmostEqual(channel._effective_stereo_volume()[0], expected)
        group.mute()
        self.assertEqual(channel._effective_stereo_volume(), (0.0, 0.0))
        group.unmute()
        self.audio.master_volume = 0.5
        self.assertAlmostEqual(channel._effective_stereo_volume()[0], expected * 0.5)
        self.audio.sound_volume = 0.25
        self.assertAlmostEqual(channel._effective_stereo_volume()[0], expected * 0.125)
        foreign = AudioManager(self.assets)
        foreign_group = foreign.create_group("foreign")
        with self.assertRaisesRegex(AudioError, "different AudioManager"):
            sound.group = foreign_group
        foreign.close()

    def test_spatial_attenuation_and_stereo_panning(self):
        attenuation, gains = spatial_audio((50, 0), (0, 0), 100)
        self.assertAlmostEqual(attenuation, 0.5)
        self.assertAlmostEqual(gains[0], 0.25)
        self.assertAlmostEqual(gains[1], 0.5)
        self.assertEqual(spatial_audio((0, 100), (0, 0), 100), (0.0, (0.0, 0.0)))
        with self.assertRaisesRegex(ValueError, "max_distance"):
            spatial_audio((0, 0), (0, 0), 0)
        with self.assertRaisesRegex(ValueError, "max_distance"):
            spatial_audio((0, 0), (0, 0), 10**1000)
        sound = self.audio.load_sound("tone.wav")
        channel = sound.play(loops=-1, position=(50, 0), max_distance=100)
        self.assertAlmostEqual(channel._effective_stereo_volume()[0], 0.25)
        self.audio.listener_position = (50, 0)
        channel.set_position((50, 0), self.audio.listener_position, 100)
        self.assertEqual(channel._effective_stereo_volume(), (1.0, 1.0))

    def test_audio_events_report_playback_and_completion(self):
        events = []
        callback = events.append
        self.audio.subscribe("sound_started", callback)
        self.audio.subscribe("sound_stopped", callback)
        sound = self.audio.load_sound("tone.wav")
        channel = sound.play()
        sound.stop()
        self.assertEqual([event.kind for event in events], ["sound_started", "sound_stopped"])
        self.assertEqual(events[0].resource, sound.path)
        self.assertEqual(events[0].channel, channel.index)
        self.assertTrue(self.audio.unsubscribe("sound_started", callback))

    def test_finished_event_is_emitted_after_short_sound_completes(self):
        events = []
        self.audio.subscribe("sound_finished", events.append)
        sound = self.audio.load_sound("tone.wav")
        sound.play()
        time.sleep(0.65)
        self.audio.update()
        self.assertEqual([event.kind for event in events], ["sound_finished"])

    def test_music_streaming_controls_transition_and_unload(self):
        first = self.audio.load_music("tone.wav")
        second = self.audio.load_music("second.wav")
        self.assertIs(first, self.audio.load_music("tone.wav"))
        first.play(loops=-1, fade_ms=10)
        self.assertTrue(first.is_playing)
        first.pause()
        self.assertTrue(first.is_paused)
        first.resume()
        self.assertTrue(first.is_playing)
        self.audio.music_volume = 0.4
        first.volume = 0.5
        self.audio.transition_music(second, fade_ms=10, fade_in_ms=10)
        time.sleep(0.03)
        self.audio.update()
        self.assertIs(self.audio.current_music, second)
        self.assertTrue(second.is_playing)
        with self.assertRaisesRegex(AudioError, "active music"):
            second.unload()
        second.stop(fade_ms=10)
        time.sleep(0.03)
        self.audio.update()
        self.assertIsNone(self.audio.current_music)
        self.assertTrue(first.unload())
        self.assertTrue(second.unload())

    def test_music_validation_and_non_looping_completion(self):
        music = self.audio.load_music("tone.wav")
        with self.assertRaisesRegex(ValueError, "loops"):
            music.play(loops=-2)
        with self.assertRaisesRegex(ValueError, "start"):
            music.play(start=float("inf"))
        with self.assertRaisesRegex(ValueError, "start"):
            music.play(start=10**1000)
        music.play(loops=0)
        time.sleep(0.65)
        self.audio.update()
        self.assertFalse(music.is_playing)

    def test_repeated_initialization_and_shutdown_releases_mixer(self):
        for _ in range(4):
            manager = AudioManager(self.assets, AudioSettings(mixer_channels=2))
            manager.initialize()
            manager.close()
            self.assertFalse(pygame.mixer.get_init())

    def test_engine_shutdown_closes_audio_and_scene_audio_sources(self):
        engine = Engine(EngineSettings(width=24, height=24), project_root=self.project_root)
        scene = engine.scene_manager.create_scene("sound-scene")
        listener = scene.create_object("listener")
        listener.transform.position = (20, 10)
        listener.add_component(AudioListener(engine.audio))
        source = scene.create_object("source")
        source.transform.position = (30, 10)
        component = source.add_component(
            AudioSource(
                engine.audio,
                "tone.wav",
                play_on_start=True,
                loop=True,
                spatial=True,
                max_distance=100,
            )
        )
        engine.scene_manager.load_scene(scene)
        self.assertIsNotNone(component.channel)
        engine.scene_manager.update(1 / 60)
        self.assertEqual(engine.audio.listener_position, Vector2(20, 10))
        channel = component.channel
        engine.scene_manager.load_scene(engine.scene_manager.create_scene("other"))
        self.assertFalse(channel.is_playing)
        engine.scene_manager.load_scene(scene)
        self.assertTrue(component.channel.is_playing)
        engine.close()
        self.assertTrue(engine.audio.closed)
        self.assertFalse(pygame.mixer.get_init())
        self.assertEqual(engine.audio.cached_sound_count, 0)
        self.assertEqual(engine.audio.cached_music_count, 0)
        self.assertEqual(engine.assets.cached_image_count, 0)

    def test_audio_manager_requires_audio_settings_type(self):
        with self.assertRaisesRegex(TypeError, "AudioSettings"):
            AudioManager(self.assets, object())

    def test_only_one_manager_can_own_the_global_pygame_mixer(self):
        self.audio.initialize()
        other = AudioManager(self.assets)
        with self.assertRaisesRegex(AudioError, "already managed"):
            other.initialize()
        other.close()

    def test_audio_settings_validate_devices_channels_and_volumes(self):
        invalid = (
            {"frequency": 7999},
            {"sample_size": 12},
            {"output_channels": 4},
            {"buffer_size": 32},
            {"mixer_channels": 0},
            {"master_volume": float("nan")},
            {"sound_volume": 1.1},
            {"music_volume": -0.1},
            {"auto_initialize": 1},
        )
        for values in invalid:
            with self.subTest(values=values), self.assertRaises((ValueError, TypeError)):
                AudioSettings(**values)

    def test_engine_can_auto_initialize_and_reports_device_failure_cleanly(self):
        settings = EngineSettings(
            width=24,
            height=24,
            audio=AudioSettings(auto_initialize=True),
        )
        with Engine(settings, project_root=self.project_root) as engine:
            self.assertTrue(engine.audio.initialized)
        self.assertFalse(pygame.mixer.get_init())

        with patch.object(pygame.mixer, "init", side_effect=pygame.error("no output device")):
            with self.assertRaisesRegex(AudioError, "no output device"):
                Engine(settings, project_root=self.project_root)
        self.assertFalse(pygame.display.get_init())

    def test_audio_check_cli_reports_success_and_device_errors(self):
        stdout = StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(engine_main(["audio-check"]), 0)
        self.assertIn("audio backend ready", stdout.getvalue())

        stderr = StringIO()
        with patch.object(pygame.mixer, "init", side_effect=pygame.error("device missing")):
            with redirect_stderr(stderr):
                self.assertEqual(engine_main(["audio-check"]), 1)
        self.assertIn("device missing", stderr.getvalue())

    def test_repeated_load_and_unload_keeps_cache_bounded(self):
        for _ in range(20):
            first = self.audio.load_sound("tone.wav")
            self.assertIs(first, self.audio.load_sound("tone.wav"))
            self.assertEqual(self.audio.cached_sound_count, 1)
            self.assertTrue(self.audio.unload_sound(first))
            self.assertEqual(self.audio.cached_sound_count, 0)


if __name__ == "__main__":
    unittest.main()
