import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import AssetError, AssetManager, Engine, EngineSettings


class AssetManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)
        self.asset_root = self.project_root / "assets"
        self.asset_root.mkdir()
        self.image_path = self.asset_root / "pixel.png"
        image = pygame.Surface((3, 2), pygame.SRCALPHA)
        image.fill((255, 40, 20, 200))
        pygame.image.save(image, self.image_path)
        self.manager = AssetManager(self.project_root)

    def tearDown(self):
        self.manager.unload_all()
        self.temp_dir.cleanup()

    def test_load_image_and_reuse_cached_surface(self):
        first = self.manager.load_image("pixel.png")
        second = self.manager.load_image(Path("pixel.png"))
        self.assertIs(first, second)
        self.assertEqual(first.get_size(), (3, 2))
        self.assertEqual(self.manager.cached_image_count, 1)
        self.assertEqual(self.manager.cached_paths, (self.image_path.resolve(),))

    def test_explicit_unload_and_reload(self):
        first = self.manager.load_image("pixel.png")
        self.assertTrue(self.manager.unload("pixel.png"))
        self.assertEqual(self.manager.cached_image_count, 0)
        self.assertFalse(self.manager.unload("pixel.png"))
        second = self.manager.load_image("pixel.png")
        self.assertIsNot(first, second)

    def test_unload_still_works_after_asset_file_is_removed(self):
        self.manager.load_image("pixel.png")
        self.image_path.unlink()
        self.assertTrue(self.manager.unload("pixel.png"))
        with self.assertRaisesRegex(AssetError, "does not exist"):
            self.manager.load_image("pixel.png")

    def test_missing_and_corrupted_assets_raise_clear_errors(self):
        with self.assertRaisesRegex(AssetError, "does not exist"):
            self.manager.load_image("missing.png")
        broken = self.asset_root / "broken.png"
        broken.write_bytes(b"not an image")
        with self.assertRaisesRegex(AssetError, "Could not load image asset"):
            self.manager.load_image("broken.png")

    def test_paths_must_remain_inside_configured_asset_directory(self):
        outside = self.project_root / "outside.png"
        outside.write_bytes(self.image_path.read_bytes())
        with self.assertRaisesRegex(AssetError, "escapes"):
            self.manager.load_image("..\\outside.png")
        with self.assertRaisesRegex(AssetError, "Absolute"):
            self.manager.load_image(outside)

        link = self.asset_root / "linked.png"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links are unavailable for this test account")
        with self.assertRaisesRegex(AssetError, "escapes"):
            self.manager.load_image("linked.png")

    def test_configured_asset_directory_must_be_inside_project(self):
        with self.assertRaisesRegex(AssetError, "inside the project"):
            AssetManager(self.project_root, asset_directory="..")
        with self.assertRaisesRegex(AssetError, "does not exist"):
            AssetManager(self.project_root / "missing")

    def test_engine_exposes_and_clears_its_asset_manager(self):
        with Engine(
            EngineSettings(width=20, height=20),
            project_root=self.project_root,
        ) as engine:
            cached = engine.assets.load_image("pixel.png")
            self.assertEqual(cached.get_size(), (3, 2))
            self.assertEqual(cached.get_at((0, 0)).a, 200)
            self.assertEqual(engine.assets.cached_image_count, 1)
        self.assertEqual(engine.assets.cached_image_count, 0)

    def test_renderer_draws_loaded_image_surface(self):
        image = self.manager.load_image("pixel.png")
        with Engine(EngineSettings(width=20, height=20)) as engine:
            result = engine.renderer.draw_image(image, 5, 6)
            self.assertEqual(result.topleft, (5, 6))
            self.assertEqual(engine.renderer._surface.get_at((5, 6))[:3], (200, 31, 15))
            with self.assertRaisesRegex(TypeError, "Pygame Surface"):
                engine.renderer.draw_image(object(), 0, 0)


if __name__ == "__main__":
    unittest.main()
