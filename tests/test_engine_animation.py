import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import (
    AnimationClip,
    AnimationComponent,
    AnimationFrame,
    AnimationPlayer,
    AssetManager,
    SceneManager,
    SpriteComponent,
    SpriteSheet,
)
from star_engine.errors import EngineError


class SpriteAnimationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)
        asset_root = self.project_root / "assets"
        asset_root.mkdir()
        self.sheet_path = asset_root / "sheet.png"
        self.colors = (
            (255, 0, 0, 255),
            (0, 255, 0, 255),
            (0, 0, 255, 255),
            (255, 255, 0, 255),
            (255, 0, 255, 255),
            (255, 255, 255, 255),
        )
        sheet = pygame.Surface((12, 8), pygame.SRCALPHA)
        for index, color in enumerate(self.colors):
            column, row = index % 3, index // 3
            sheet.fill(color, (column * 4, row * 4, 4, 4))
        pygame.image.save(sheet, self.sheet_path)
        self.assets = AssetManager(self.project_root)
        self.sheet = SpriteSheet(
            self.assets,
            "sheet.png",
            4,
            4,
            columns=3,
            rows=2,
        )

    def tearDown(self):
        self.assets.unload_all()
        self.temp_dir.cleanup()

    def test_sheet_frames_are_cached_views_over_shared_asset(self):
        first = self.sheet.get_frame(1, 0)
        again = self.sheet.get_frame(1, 0)
        self.assertIs(first, again)
        self.assertEqual(first.get_at((0, 0)), self.colors[1])
        self.assertIs(first.get_parent(), self.sheet.image)
        self.assertEqual(self.sheet.frame_count, 6)
        self.assertEqual(self.sheet.cached_frame_count, 1)
        self.assertIs(self.sheet.get_frame_by_index(4), self.sheet.get_frame(1, 1))
        self.assertEqual(self.assets.cached_image_count, 1)

    def test_sheet_infers_grid_and_rejects_invalid_dimensions_or_frames(self):
        inferred = SpriteSheet(self.assets, "sheet.png", 4, 4)
        self.assertEqual((inferred.columns, inferred.rows), (3, 2))
        for width, height, columns, rows in (
            (0, 4, None, None),
            (4, -1, None, None),
            (4, 4, 4, None),
            (4, 4, None, 3),
            (4, 4, True, None),
        ):
            with self.subTest(width=width, height=height, columns=columns, rows=rows):
                with self.assertRaises((TypeError, ValueError)):
                    SpriteSheet(
                        self.assets,
                        "sheet.png",
                        width,
                        height,
                        columns=columns,
                        rows=rows,
                    )
        with self.assertRaises(IndexError):
            self.sheet.get_frame(3, 0)
        with self.assertRaises(IndexError):
            self.sheet.get_frame(0, 2)
        with self.assertRaises(IndexError):
            self.sheet.get_frame_by_index(6)
        with self.assertRaises(TypeError):
            self.sheet.get_frame(0.5, 0)

    def test_clips_validate_definitions_and_support_individual_frame_times(self):
        clip = AnimationClip(
            "custom",
            [0, (1, 0), AnimationFrame((2, 1), duration=0.25)],
            frame_duration=0.1,
        )
        self.assertEqual(clip.duration_for(0), 0.1)
        self.assertEqual(clip.duration_for(2), 0.25)
        invalid = (
            ({"name": "", "frames": [0]}, ValueError),
            ({"name": "empty", "frames": []}, ValueError),
            ({"name": "bad frame", "frames": [-1]}, ValueError),
            ({"name": "bad coordinate", "frames": [(1, -1)]}, ValueError),
            ({"name": "bad duration", "frames": [0], "frame_duration": 0}, ValueError),
            ({"name": "bad loop", "frames": [0], "loop": 1}, TypeError),
        )
        for kwargs, error in invalid:
            with self.subTest(kwargs=kwargs), self.assertRaises(error):
                AnimationClip(**kwargs)
        with self.assertRaises(ValueError):
            AnimationFrame(0, duration=float("inf"))
        with self.assertRaises(IndexError):
            AnimationPlayer(self.sheet, [AnimationClip("outside", [6])])

    def test_frame_timing_looping_and_large_delta_clamping(self):
        player = AnimationPlayer(
            self.sheet,
            [AnimationClip("walk", [0, 1, 2], frame_duration=0.1)],
            max_delta_time=0.1,
        )
        player.play("walk")
        player.update(0.099)
        self.assertEqual(player.frame_index, 0)
        player.update(0.001)
        self.assertEqual(player.frame_index, 1)
        player.update(0.1)
        self.assertEqual(player.frame_index, 2)
        player.update(0.1)
        self.assertEqual(player.frame_index, 0)
        player.update(5)
        self.assertEqual(player.frame_index, 1)
        self.assertFalse(player.is_finished)

    def test_one_shot_completion_pause_resume_stop_and_reset(self):
        player = AnimationPlayer(
            self.sheet,
            [AnimationClip("jump", [0, 1, 2], frame_duration=0.1, loop=False)],
        )
        player.play("jump")
        player.update(0.1)
        self.assertEqual(player.frame_index, 1)
        player.pause()
        player.update(0.1)
        self.assertEqual(player.frame_index, 1)
        player.resume()
        player.update(0.1)
        self.assertEqual(player.frame_index, 2)
        player.update(0.1)
        self.assertTrue(player.is_finished)
        self.assertFalse(player.is_playing)
        self.assertEqual(player.frame_index, 2)
        player.reset()
        self.assertFalse(player.is_finished)
        self.assertEqual(player.frame_index, 0)
        player.play("jump")
        player.stop()
        self.assertEqual(player.current_animation, "jump")
        self.assertFalse(player.is_playing)

    def test_switching_animation_and_replaying_same_clip(self):
        player = AnimationPlayer(
            self.sheet,
            [
                AnimationClip("idle", [0, 1], frame_duration=0.1),
                AnimationClip("run", [3, 4, 5], frame_duration=0.1),
            ],
        )
        player.play("idle")
        player.update(0.1)
        player.play("idle")
        self.assertEqual(player.frame_index, 1)
        player.play("run")
        self.assertEqual(player.current_animation, "run")
        self.assertEqual(player.frame_index, 0)
        self.assertEqual(player.current_frame.get_at((0, 0)), self.colors[3])
        with self.assertRaisesRegex(EngineError, "Unknown animation"):
            player.play("missing")
        with self.assertRaisesRegex(EngineError, "already exists"):
            player.add_clip(AnimationClip("run", [0]))

    def test_delta_time_validation_and_frame_rate_independence(self):
        outcomes = []
        for fps in (30, 60, 120):
            player = AnimationPlayer(
                self.sheet,
                [AnimationClip("loop", [0, 1, 2, 3], frame_duration=0.11)],
                max_delta_time=0.1,
            )
            player.play("loop")
            for _ in range(fps):
                player.update(1 / fps)
            outcomes.append((player.frame_index, player.is_finished))
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[1], outcomes[2])
        player = AnimationPlayer(self.sheet, [AnimationClip("idle", [0])])
        for invalid in (-0.1, float("inf"), float("nan"), True):
            with self.subTest(delta_time=invalid), self.assertRaises(ValueError):
                player.update(invalid)
        for invalid in (0, -1, float("inf")):
            with self.subTest(speed=invalid), self.assertRaises(ValueError):
                player.speed = invalid

    def test_animation_component_updates_existing_sprite_component(self):
        scenes = SceneManager()
        scene = scenes.create_scene("animated")
        scenes.load_scene(scene)
        game_object = scene.create_object("character")
        sprite = game_object.add_component(SpriteComponent(self.assets, "sheet.png"))
        player = AnimationPlayer(
            self.sheet,
            [
                AnimationClip("idle", [0, 1], frame_duration=0.1),
                AnimationClip("walk", [(0, 1), (1, 1)], frame_duration=0.1),
            ],
        )
        player.play("idle")
        game_object.add_component(AnimationComponent(player))
        self.assertIs(sprite.image, self.sheet.get_frame(0, 0))
        scenes.update(0.1)
        self.assertIs(sprite.image, self.sheet.get_frame(1, 0))
        player.play("walk")
        scenes.update(0)
        self.assertIs(sprite.image, self.sheet.get_frame(0, 1))
        player.pause()
        scenes.update(0.1)
        self.assertIs(sprite.image, self.sheet.get_frame(0, 1))
        player.resume()
        scenes.update(0.1)
        self.assertIs(sprite.image, self.sheet.get_frame(1, 1))

    def test_animation_component_requires_a_sprite_component(self):
        scenes = SceneManager()
        scene = scenes.create_scene("missing-sprite")
        scenes.load_scene(scene)
        game_object = scene.create_object("character")
        player = AnimationPlayer(self.sheet, [AnimationClip("idle", [0])])
        with self.assertRaisesRegex(EngineError, "requires a SpriteComponent"):
            game_object.add_component(AnimationComponent(player))


if __name__ == "__main__":
    unittest.main()
