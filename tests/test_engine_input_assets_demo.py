import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Engine


class InputAssetsDemoTests(unittest.TestCase):
    def test_demo_moves_player_by_keyboard_and_mouse_and_renders_cached_image(self):
        project_root = Path(__file__).resolve().parents[1]
        demo_path = project_root / "examples" / "engine" / "input_assets_demo.py"
        original_run = Engine.run
        checks = []

        def verify_interaction(engine, **_kwargs):
            scene = engine.scene_manager.active_scene
            player = scene.get_object("Player")

            engine.input.begin_frame()
            engine.input.process_event(
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d, repeat=False)
            )
            engine.scene_manager.update(0.1)
            self.assertAlmostEqual(player.transform.position.x, 408)

            engine.input.begin_frame()
            engine.input.process_event(
                pygame.event.Event(
                    pygame.MOUSEMOTION,
                    pos=(100, 120),
                    rel=(0, 0),
                    buttons=(0, 0, 0),
                )
            )
            engine.input.process_event(
                pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(100, 120))
            )
            engine.scene_manager.update(0)
            self.assertEqual(
                (player.transform.position.x, player.transform.position.y),
                (68, 88),
            )
            self.assertEqual(engine.assets.cached_image_count, 1)

            engine.renderer.clear((0, 0, 0))
            engine.scene_manager.render(engine.renderer)
            self.assertEqual(engine.renderer._surface.get_at((100, 120))[:3], (255, 205, 70))
            checks.append(True)

        try:
            Engine.run = verify_interaction
            runpy.run_path(str(demo_path), run_name="__main__")
        finally:
            Engine.run = original_run
        self.assertEqual(checks, [True])


if __name__ == "__main__":
    unittest.main()
