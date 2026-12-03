import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Engine, EngineProfiler, BenchmarkRunner
from star_engine.performance.benchmark import (
    BenchmarkEnvironment,
    current_benchmark_environment,
)
from star_engine.graphics.camera import Camera2D
from star_engine.graphics.sprite import SpriteComponent
from star_engine.resources.asset_manager import AssetManager


class EnginePerformanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "assets").mkdir()
        self.engine = Engine(project_root=self.root, profiling=True)

    def tearDown(self):
        self.engine.close()
        self.temp.cleanup()

    def test_profiler_records_frame_and_section_statistics(self):
        scene = self.engine.scene_manager.create_scene("profile")
        self.engine.scene_manager.load_scene(scene)
        self.engine.profiler.reset()
        self.engine.profiler.begin_frame()
        with self.engine.profiler.measure("update"):
            scene.update(1 / 60)
        with self.engine.profiler.measure("render"):
            self.engine.renderer.clear((0, 0, 0))
        self.engine.profiler.end_frame()

        stats = self.engine.profiler.statistics()
        self.assertEqual(stats.frames, 1)
        self.assertGreater(stats.average_frame_ms, 0)
        self.assertEqual(len(self.engine.profiler.section_seconds("update")), 1)
        self.assertEqual(len(self.engine.profiler.section_seconds("render")), 1)

    def test_memory_snapshot_tracks_object_component_and_script_counts(self):
        scene = self.engine.scene_manager.create_scene("memory")
        for index in range(3):
            scene.create_object(f"object-{index}")
        self.engine.scene_manager.load_scene(scene)
        snapshot = self.engine.profiler.memory_snapshot()
        self.assertEqual(snapshot.active_game_objects, 3)
        self.assertGreaterEqual(snapshot.active_components, 3)

    def test_benchmark_runner_records_repeatable_statistics(self):
        environment = BenchmarkEnvironment(
            operating_system="test",
            machine="test",
            processor="test",
            python_version="test",
            pygame_ce_version=pygame.version.ver,
            pymunk_version="test",
            engine_version="0.9.0",
            resolution=(800, 600),
            target_fps=60,
        )
        result = BenchmarkRunner(environment).run(
            "small loop",
            lambda: sum(range(100)),
            repetitions=3,
            warmup_seconds=0,
        )
        self.assertEqual(result.repetitions, 3)
        self.assertGreaterEqual(result.worst_seconds, result.average_seconds)

    def test_profiler_can_be_disabled_without_section_overhead(self):
        profiler = EngineProfiler(enabled=False)
        profiler.begin_frame()
        with profiler.measure("disabled"):
            pass
        profiler.end_frame()
        self.assertEqual(profiler.statistics().frames, 0)
        self.assertEqual(profiler.section_seconds("disabled"), ())

    def test_renderer_caches_identical_transformed_sprites(self):
        surface = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.image.save(surface, str(self.root / "assets" / "cache.png"))
        scene = self.engine.scene_manager.create_scene("cache")
        obj = scene.create_object("sprite")
        sprite = obj.add_component(SpriteComponent(self.engine.assets, "cache.png"))
        sprite.set_image(surface)
        scene.camera = Camera2D()
        self.engine.scene_manager.load_scene(scene)
        obj.transform.position = (100, 100)
        self.engine.renderer.draw_sprite(surface, (100, 100), scale=(2, 2))
        first = self.engine.renderer.sprite_cache_size
        self.engine.renderer.draw_sprite(surface, (100, 100), scale=(2, 2))
        self.assertEqual(self.engine.renderer.sprite_cache_size, first)
        self.assertGreater(first, 0)

    def test_asset_manager_reports_cached_resource_memory(self):
        image_path = self.root / "assets" / "tiny.png"
        pygame.image.save(pygame.Surface((8, 8), pygame.SRCALPHA), str(image_path))
        image = self.engine.assets.load_image("tiny.png")
        snapshot = self.engine.profiler.memory_snapshot()
        self.assertEqual(snapshot.loaded_textures, 1)
        self.assertGreater(snapshot.asset_cache_bytes, 0)


if __name__ == "__main__":
    unittest.main()
