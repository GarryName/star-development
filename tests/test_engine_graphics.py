import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import (
    AssetError,
    AssetManager,
    Camera2D,
    SceneManager,
    SpriteComponent,
    TileMapComponent,
    Vector2,
)
from star_engine.graphics.renderer import Renderer


class GraphicsSystemTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)
        asset_root = self.project_root / "assets"
        asset_root.mkdir()
        self.image_path = asset_root / "sprite.png"
        image = pygame.Surface((4, 2), pygame.SRCALPHA)
        image.fill((255, 0, 0, 255), (0, 0, 2, 2))
        image.fill((0, 0, 255, 255), (2, 0, 2, 2))
        pygame.image.save(image, self.image_path)
        quadrants = pygame.Surface((2, 2), pygame.SRCALPHA)
        quadrants.set_at((0, 0), (255, 0, 0, 255))
        quadrants.set_at((1, 0), (0, 255, 0, 255))
        quadrants.set_at((0, 1), (0, 0, 255, 255))
        quadrants.set_at((1, 1), (255, 255, 255, 255))
        pygame.image.save(quadrants, asset_root / "quadrants.png")
        atlas = pygame.Surface((4, 2), pygame.SRCALPHA)
        atlas.fill((255, 0, 0, 255), (0, 0, 2, 2))
        atlas.fill((0, 0, 255, 255), (2, 0, 2, 2))
        pygame.image.save(atlas, asset_root / "tiles.png")

        self.assets = AssetManager(self.project_root)
        self.surface = pygame.Surface((100, 80), pygame.SRCALPHA)
        self.renderer = Renderer(self.surface)
        self.scenes = SceneManager()
        self.scene = self.scenes.create_scene("graphics")
        self.scenes.load_scene(self.scene)

    def tearDown(self):
        self.assets.unload_all()
        self.temp_dir.cleanup()

    def test_sprite_uses_cached_image_and_applies_transform(self):
        player = self.scene.create_object("player")
        player.transform.position = (20, 15)
        player.transform.scale = (2, 2)
        sprite = player.add_component(
            SpriteComponent(
                self.assets,
                "sprite.png",
                anchor=(0, 0),
                origin=(0, 0),
            )
        )
        second = self.scene.create_object("second")
        second.add_component(SpriteComponent(self.assets, "sprite.png"))

        self.assertIs(sprite.image, self.assets.load_image("sprite.png"))
        self.assertEqual(self.assets.cached_image_count, 1)
        self.renderer.clear((0, 0, 0, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((21, 16))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((27, 16))[:3], (0, 0, 255))

    def test_sprite_rotation_returns_transformed_bounds(self):
        image = self.assets.load_image("sprite.png")
        bounds = self.renderer.draw_sprite(
            image,
            (50, 40),
            rotation=90,
        )
        self.assertEqual(bounds.size, (2, 4))

    def test_tilemap_renders_atlas_tiles_using_game_object_transform(self):
        tilemap_object = self.scene.create_object("map")
        tilemap_object.transform.position = (10, 10)
        tilemap = tilemap_object.add_component(
            TileMapComponent(
                self.assets,
                "tiles.png",
                tile_size=(2, 2),
                tiles={(0, 0): 0, (1, 0): 1},
            )
        )
        self.renderer.clear((0, 0, 0, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((10, 10))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((12, 10))[:3], (0, 0, 255))
        self.assertEqual(tilemap.get_tile(1, 0), 1)
        self.assertTrue(tilemap.remove_tile(1, 0))
        self.assertIsNone(tilemap.get_tile(1, 0))

    def test_tilemap_validates_cells_and_tile_size(self):
        with self.assertRaisesRegex(ValueError, "positive integers"):
            TileMapComponent(self.assets, "tiles.png", tile_size=(0, 16))
        with self.assertRaisesRegex(ValueError, "non-negative"):
            TileMapComponent(
                self.assets, "tiles.png", tiles={(0, 0): -1}
            )
        with self.assertRaisesRegex(TypeError, "integers"):
            TileMapComponent(
                self.assets, "tiles.png", tiles={(0.5, 0): 0}
            )

    def test_tilemap_reports_tile_ids_outside_the_tileset(self):
        tilemap_object = self.scene.create_object("invalid_map")
        tilemap_object.add_component(
            TileMapComponent(
                self.assets,
                "tiles.png",
                tile_size=(2, 2),
                tiles={(0, 0): 2},
            )
        )
        with self.assertRaisesRegex(ValueError, "outside"):
            self.scenes.render(self.renderer)

    def test_sprite_flips_and_alpha_are_applied_without_mutating_cache(self):
        player = self.scene.create_object("player")
        player.transform.position = (50, 40)
        player.add_component(
            SpriteComponent(
                self.assets,
                "quadrants.png",
                anchor=(0.5, 0.5),
                origin=(0.5, 0.5),
                flip_x=True,
                flip_y=True,
                alpha=128,
            )
        )
        cached = self.assets.load_image("quadrants.png")
        self.renderer.clear((0, 0, 0, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((49, 39)), (128, 128, 128, 255))
        self.assertEqual(self.surface.get_at((50, 39)), (0, 0, 128, 255))
        self.assertEqual(self.surface.get_at((49, 40)), (0, 128, 0, 255))
        self.assertEqual(self.surface.get_at((50, 40)), (128, 0, 0, 255))
        self.assertEqual(cached.get_at((0, 0)), (255, 0, 0, 255))

    def test_sprite_tint_visibility_and_missing_asset(self):
        player = self.scene.create_object("player")
        sprite = player.add_component(
            SpriteComponent(
                self.assets,
                "sprite.png",
                anchor=(0, 0),
                origin=(0, 0),
                tint=(0, 255, 0),
            )
        )
        self.renderer.clear((0, 0, 0, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((0, 0))[:3], (0, 0, 0))
        sprite.visible = False
        self.renderer.clear((4, 5, 6, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((0, 0))[:3], (4, 5, 6))

        another = self.scene.create_object("missing")
        with self.assertRaisesRegex(AssetError, "does not exist"):
            another.add_component(SpriteComponent(self.assets, "missing.png"))

    def test_camera_world_and_screen_conversions_include_rotation_and_viewport(self):
        camera = Camera2D(
            (100, 50),
            zoom=2,
            rotation=90,
            viewport=(10, 20, 80, 60),
        )
        center = camera.world_to_screen((100, 50))
        self.assertEqual(center, Vector2(50, 50))
        self.assertEqual(camera.world_to_screen((110, 50)), Vector2(50, 30))
        self.assertAlmostEqual(
            camera.screen_to_world((50, 30)).x,
            110,
        )
        self.assertAlmostEqual(
            camera.screen_to_world((50, 30)).y,
            50,
        )
        camera.move((10, -5))
        self.assertEqual(camera.position, Vector2(110, 45))

    def test_camera_follow_smoothing_and_boundary_clamping(self):
        camera = Camera2D(
            viewport=(0, 0, 40, 20),
            boundaries=(0, 0, 100, 80),
            follow_smoothing=1,
        )
        self.scene.camera = camera
        target = self.scene.create_object("target")
        target.transform.position = (70, 60)
        camera.follow(target)
        self.assertEqual(camera.position, Vector2())
        camera.viewport_rect((100, 80))
        self.scenes.update(1)
        self.assertGreater(camera.position.x, 19)
        self.assertLess(camera.position.x, target.transform.position.x)
        target.transform.position = (1000, 1000)
        camera.follow_smoothing = 0
        self.scenes.update(0)
        self.assertEqual(camera.position, Vector2(80, 70))

    def test_camera_clips_viewport_and_transforms_world_primitives(self):
        camera = Camera2D(viewport=(10, 10, 20, 20))
        self.renderer.clear((0, 0, 0, 255))
        with self.renderer.world(camera):
            self.renderer.draw_rect(-20, -20, 60, 60, (255, 0, 0))
        self.assertEqual(self.surface.get_at((9, 10))[:3], (0, 0, 0))
        self.assertEqual(self.surface.get_at((10, 10))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((29, 29))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((30, 30))[:3], (0, 0, 0))

    def test_camera_zoom_moves_sprite_and_screen_space_scope_bypasses_camera(self):
        camera = Camera2D((0, 0), zoom=2, viewport=(10, 10, 80, 60))
        self.scene.camera = camera
        player = self.scene.create_object("player")
        player.transform.position = (0, 0)
        player.add_component(
            SpriteComponent(
                self.assets,
                "sprite.png",
                anchor=(0.5, 0.5),
                origin=(0.5, 0.5),
            )
        )
        self.renderer.clear((0, 0, 0, 255))
        self.scenes.render(self.renderer)
        self.assertEqual(self.surface.get_at((47, 39))[:3], (255, 0, 0))
        with self.renderer.world(camera):
            with self.renderer.screen_space():
                self.renderer.draw_rect(1, 1, 2, 2, (0, 255, 0))
        self.assertEqual(self.surface.get_at((1, 1))[:3], (0, 255, 0))

    def test_camera_rejects_invalid_values_and_clears_destroyed_target(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            Camera2D(zoom=0)
        with self.assertRaisesRegex(ValueError, "positive"):
            Camera2D(viewport=(0, 0, 0, 20))
        with self.assertRaisesRegex(ValueError, "finite"):
            Camera2D(rotation=float("inf"))
        camera = Camera2D()
        target = self.scene.create_object("target")
        camera.follow(target)
        target.destroy()
        camera.update(0, viewport_size=(100, 80))
        self.assertIsNone(camera.follow_target)


if __name__ == "__main__":
    unittest.main()
