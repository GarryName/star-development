import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Engine, EngineSettings
from star_engine.cli import main
from star_engine.errors import EngineError


class EngineSettingsTests(unittest.TestCase):
    def test_default_and_custom_window_settings(self):
        self.assertEqual(EngineSettings().width, 800)
        self.assertEqual(EngineSettings().height, 600)
        self.assertEqual(EngineSettings().target_fps, 60)
        settings = EngineSettings(640, 480, "Test", 30, (10, 20, 30))
        self.assertEqual((settings.width, settings.height, settings.target_fps), (640, 480, 30))

    def test_invalid_window_settings_are_rejected(self):
        invalid = [
            {"width": 0},
            {"height": -1},
            {"width": True},
            {"target_fps": 0},
            {"target_fps": 1001},
            {"title": ""},
            {"background": (0, 0, 256)},
            {"background": (0, 0, 0.5)},
        ]
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValueError):
                EngineSettings(**values)


class EngineCliTests(unittest.TestCase):
    def test_launch_without_arguments_starts_demo(self):
        with patch("star_engine.cli._run_demo") as run_demo:
            self.assertEqual(main([]), 0)
        run_demo.assert_called_once_with()

    def test_demo_subcommand_starts_demo(self):
        with patch("star_engine.cli._run_demo") as run_demo:
            self.assertEqual(main(["demo"]), 0)
        run_demo.assert_called_once_with()


class EngineLoopTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(EngineSettings(width=160, height=120, target_fps=60))

    def tearDown(self):
        self.engine.close()

    def test_window_setup_and_shape_drawing(self):
        self.assertEqual(self.engine.renderer.size, (160, 120))
        self.engine.renderer.clear((1, 2, 3))
        self.engine.renderer.draw_rect(5, 6, 20, 10, (255, 0, 0))
        self.engine.renderer.draw_circle(50, 50, 8, (0, 255, 0))
        self.engine.renderer.draw_line((0, 0), (100, 100), (0, 0, 255))
        self.assertEqual(self.engine.renderer._surface.get_at((10, 12))[:3], (255, 0, 0))

    def test_draw_calls_reject_invalid_geometry_or_colors(self):
        with self.assertRaisesRegex(ValueError, "must be positive"):
            self.engine.renderer.draw_rect(0, 0, 0, 10, (255, 255, 255))
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.engine.renderer.draw_circle(float("inf"), 0, 5, (255, 255, 255))
        with self.assertRaisesRegex(ValueError, "signed 32-bit"):
            self.engine.renderer.draw_circle(10**1000, 0, 5, (255, 255, 255))
        with self.assertRaisesRegex(ValueError, "channels"):
            self.engine.renderer.draw_line((0, 0), (10, 10), (300, 0, 0))

    def test_loop_updates_draws_processes_quit_and_closes(self):
        deltas = []
        drawn = []
        events = []

        def update(delta_time):
            deltas.append(delta_time)
            pygame.event.post(pygame.event.Event(pygame.QUIT))

        def draw(renderer):
            drawn.append(renderer.size)
            renderer.draw_rect(0, 0, 10, 10, (255, 0, 0))

        self.engine.run(update=update, draw=draw, on_event=events.append)
        self.assertEqual(len(deltas), 1)
        self.assertGreaterEqual(deltas[0], 0)
        self.assertEqual(drawn, [(160, 120)])
        self.assertEqual(events[-1].kind, "quit")
        self.assertFalse(self.engine.running)
        self.assertFalse(pygame.display.get_init())

    def test_frame_limit_and_exception_always_release_window(self):
        updates = []
        self.engine.run(update=updates.append, max_frames=2)
        self.assertEqual(len(updates), 2)
        self.assertFalse(pygame.display.get_init())

        self.engine = Engine(EngineSettings(width=80, height=60))
        with self.assertRaisesRegex(RuntimeError, "game update failed"):
            self.engine.run(update=lambda _: (_ for _ in ()).throw(RuntimeError("game update failed")))
        self.assertFalse(pygame.display.get_init())

    def test_run_rejects_invalid_frame_limit_without_closing(self):
        with self.assertRaisesRegex(ValueError, "max_frames"):
            self.engine.run(max_frames=-1)
        self.assertTrue(pygame.display.get_init())


if __name__ == "__main__":
    unittest.main()
