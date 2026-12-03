import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import (
    Camera2D,
    ParallaxBackground,
    ParallaxLayer,
    SceneManager,
    SpriteComponent,
    TextRenderer,
)
from star_engine.errors import EngineError
from star_engine.graphics.renderer import Renderer
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.component import Component


class DrawRecorder(Component):
    def __init__(self, value, output):
        super().__init__()
        self.value = value
        self.output = output

    def on_render(self, renderer):
        self.output.append(self.value)


class SolidRect(Component):
    def __init__(self, color):
        super().__init__()
        self.color = color

    def on_render(self, renderer):
        renderer.draw_rect(0, 0, 10, 10, self.color)


class RenderLayerTests(unittest.TestCase):
    def setUp(self):
        self.surface = pygame.Surface((100, 60), pygame.SRCALPHA)
        self.renderer = Renderer(self.surface)
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("layers")
        self.manager.load_scene(self.scene)

    def test_layers_and_objects_render_in_documented_stable_order(self):
        self.scene.create_layer("background", -10)
        self.scene.create_layer("foreground", 10)
        output = []
        objects = (
            self.scene.create_object("front", layer="foreground"),
            self.scene.create_object("second", draw_priority=1),
            self.scene.create_object("first"),
            self.scene.create_object("same-priority", draw_priority=1),
        )
        for game_object in objects:
            game_object.add_component(DrawRecorder(game_object.name, output))
        self.manager.render(self.renderer)
        self.assertEqual(output, ["first", "second", "same-priority", "front"])

    def test_sprite_depth_orders_sprites_and_layer_visibility_skips_content(self):
        output = []
        self.scene.create_layer("hidden", 5, visible=False)
        self.scene.create_layer("disabled", 6, enabled=False)
        low = self.scene.create_object("low-depth")
        high = self.scene.create_object("high-depth")
        hidden = self.scene.create_object("hidden", layer="hidden")
        disabled = self.scene.create_object("disabled", layer="disabled")
        for game_object, depth in ((low, -1), (high, 4)):
            game_object.add_component(DrawRecorder(game_object.name, output))
            game_object.draw_priority = 0
        hidden.add_component(DrawRecorder("hidden", output))
        disabled.add_component(DrawRecorder("disabled", output))

        # A real SpriteComponent supplies the depth key; use its mutable API.
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "assets").mkdir()
            image = pygame.Surface((1, 1), pygame.SRCALPHA)
            pygame.image.save(image, root / "assets" / "dot.png")
            assets = AssetManager(root)
            for game_object, depth in ((low, -1), (high, 4)):
                game_object.add_component(SpriteComponent(assets, "dot.png", depth=depth))
            output.clear()
            self.manager.render(self.renderer)
            self.assertEqual(output, ["low-depth", "high-depth"])
            assets.unload_all()

    def test_invalid_layers_and_layer_properties_are_reported(self):
        with self.assertRaisesRegex(EngineError, "Unknown render layer"):
            self.scene.create_object("invalid", layer="not-created")
        with self.assertRaisesRegex(EngineError, "already exists"):
            self.scene.create_layer("default", 1)
        layer = self.scene.create_layer("overlay", 5)
        with self.assertRaises(ValueError):
            layer.opacity = 1.1
        with self.assertRaises(TypeError):
            layer.enabled = 1

    def test_layer_opacity_blends_object_primitives(self):
        self.surface.fill((0, 0, 255, 255))
        layer = self.scene.create_layer("fade", 1, opacity=0.5)
        self.scene.create_object("red", layer=layer.identifier).add_component(
            SolidRect((255, 0, 0))
        )
        self.manager.render(self.renderer)
        pixel = self.surface.get_at((5, 5))
        self.assertGreater(pixel.r, 100)
        self.assertGreater(pixel.b, 100)


class TransparencyAndParallaxTests(unittest.TestCase):
    def setUp(self):
        self.surface = pygame.Surface((100, 40), pygame.SRCALPHA)
        self.renderer = Renderer(self.surface)

    def test_layer_opacity_and_alpha_primitives_blend_without_source_mutation(self):
        self.surface.fill((0, 0, 255, 255))
        image = pygame.Surface((4, 4), pygame.SRCALPHA)
        image.fill((255, 0, 0, 255))
        # Exercise renderer opacity directly for a sprite-like image.
        with self.renderer.opacity(0.5):
            self.renderer.draw_sprite(image, (10, 10), anchor=(0, 0), origin=(0, 0))
        pixel = self.surface.get_at((10, 10))
        self.assertGreater(pixel.b, 100)
        self.assertGreater(pixel.r, 100)
        self.assertEqual(image.get_at((0, 0)), (255, 0, 0, 255))

        self.renderer.draw_rect(20, 0, 10, 10, (255, 0, 0, 128))
        blended = self.surface.get_at((22, 2))
        self.assertGreater(blended.r, 0)
        self.assertGreater(blended.b, 0)

    def test_sprite_opacity_fades_with_delta_time_and_preserves_cached_image(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "assets").mkdir()
            image = pygame.Surface((2, 2), pygame.SRCALPHA)
            image.fill((255, 255, 255, 255))
            pygame.image.save(image, root / "assets" / "white.png")
            assets = AssetManager(root)
            source = assets.load_image("white.png")
            manager = SceneManager()
            scene = manager.create_scene("fade")
            manager.load_scene(scene)
            character = scene.create_object("fade")
            character.transform.position = (50, 20)
            sprite = character.add_component(
                SpriteComponent(assets, "white.png", opacity=0.2, tint=(255, 0, 0))
            )
            sprite.fade_to(0.8, 1)
            manager.update(0.5)
            self.assertAlmostEqual(sprite.opacity, 0.5)
            self.renderer.clear((0, 0, 0, 255))
            manager.render(self.renderer)
            pixel = self.surface.get_at((49, 19))
            self.assertGreater(pixel.r, 0)
            self.assertEqual(source.get_at((0, 0)), (255, 255, 255, 255))
            manager.update(0.5)
            self.assertEqual(sprite.opacity, 0.8)
            assets.unload_all()

    def test_parallax_layers_scroll_repeat_and_keep_source_surfaces_unchanged(self):
        image = pygame.Surface((10, 10), pygame.SRCALPHA)
        image.fill((20, 40, 60, 255))
        camera = Camera2D(
            (0, 0),
            viewport=(0, 0, 100, 40),
        )
        parallax = ParallaxBackground(camera)
        parallax.add_layer(ParallaxLayer(image, speed=(0.5, 0.5)))
        repeated = ParallaxLayer(image, speed=(1, 1), repeat=True, scale=1)
        parallax.add_layer(repeated)

        self.surface.fill((0, 0, 0, 255))
        first_rects = self.renderer.draw_parallax(parallax.layers[0], camera)
        self.assertEqual(first_rects[0].topleft, (50, 20))
        camera.position = (20, 0)
        second_rects = self.renderer.draw_parallax(parallax.layers[0], camera)
        self.assertEqual(second_rects[0].topleft, (40, 20))
        repeated_rects = self.renderer.draw_parallax(repeated, camera)
        self.assertGreater(len(repeated_rects), 1)
        self.assertEqual(self.surface.get_at((99, 39))[:3], (20, 40, 60))
        self.assertEqual(image.get_alpha(), 255)
        parallax.render(self.renderer)

    def test_parallax_validation_and_layer_visibility(self):
        background = ParallaxBackground()
        background.add_layer(ParallaxLayer(pygame.Surface((2, 2))))
        background.visible = False
        self.surface.fill((1, 2, 3))
        background.render(self.renderer)
        self.assertEqual(self.surface.get_at((0, 0))[:3], (1, 2, 3))
        with self.assertRaises(ValueError):
            ParallaxLayer(pygame.Surface((1, 1)), scale=0)
        with self.assertRaises(ValueError):
            ParallaxLayer(pygame.Surface((1, 1)), opacity=2)

    def test_primitives_and_text_rendering(self):
        self.renderer.clear((0, 0, 0, 255))
        self.renderer.draw_ellipse(5, 5, 20, 12, (255, 0, 0))
        self.renderer.draw_polygon([(35, 5), (50, 5), (42, 18)], (0, 255, 0))
        self.renderer.draw_rect(60, 5, 20, 12, (0, 0, 255))
        self.renderer.draw_outline_rect(5, 25, 20, 10, (255, 255, 0), line_width=2)
        text = TextRenderer(self.renderer)
        rect = text.draw_text("STAR", 30, 25, size=14)
        text.draw_text("STAR", 30, 25, size=14)
        self.assertGreater(rect.width, 0)
        self.assertEqual(text.cached_font_count, 1)
        self.assertEqual(self.surface.get_at((15, 10))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((65, 10))[:3], (0, 0, 255))


if __name__ == "__main__":
    unittest.main()
