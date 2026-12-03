import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Engine, EngineSettings, InputManager


class InputManagerTests(unittest.TestCase):
    def setUp(self):
        self.input = InputManager()

    def test_key_press_held_release_and_frame_edges(self):
        key = pygame.K_w
        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=key, repeat=False))
        self.assertTrue(self.input.is_key_down("w"))
        self.assertTrue(self.input.is_key_held(key))
        self.assertTrue(self.input.was_key_pressed("w"))
        self.assertFalse(self.input.was_key_released(key))

        self.input.begin_frame()
        self.assertTrue(self.input.is_key_down(key))
        self.assertFalse(self.input.was_key_pressed(key))
        self.input.process_event(pygame.event.Event(pygame.KEYUP, key=key))
        self.assertFalse(self.input.is_key_down(key))
        self.assertTrue(self.input.was_key_released("w"))

        self.input.begin_frame()
        self.assertFalse(self.input.was_key_released(key))

    def test_multiple_keys_and_duplicate_key_events_do_not_duplicate_edges(self):
        events = []
        self.input.add_event_listener(events.append)
        key_down = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, repeat=False)
        self.input.process_event(key_down)
        self.input.process_event(key_down)
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d, repeat=False))
        self.assertEqual(self.input.keys_down, frozenset((pygame.K_a, pygame.K_d)))
        self.assertEqual(self.input._keys_pressed, {pygame.K_a, pygame.K_d})
        self.assertEqual([event.kind for event in events], ["key_down", "key_down", "key_down"])

    def test_key_action_mappings_support_multiple_keys_and_edges(self):
        self.input.bind_action("move_left", ("a", "left"))
        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
        self.assertTrue(self.input.is_action_down("move_left"))
        self.assertTrue(self.input.was_action_pressed("move_left"))

        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
        self.input.process_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_a))
        self.assertTrue(self.input.is_action_down("move_left"))
        self.assertFalse(self.input.was_action_released("move_left"))

        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT))
        self.assertTrue(self.input.was_action_released("move_left"))
        self.assertFalse(self.input.is_action_down("move_left"))

    def test_action_edges_capture_a_press_and_release_within_one_frame(self):
        self.input.bind_action("jump", "space")
        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.input.process_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE))
        self.assertFalse(self.input.is_action_down("jump"))
        self.assertTrue(self.input.was_action_pressed("jump"))
        self.assertTrue(self.input.was_action_released("jump"))

    def test_action_mapping_validation_and_unbinding(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            self.input.bind_action("empty", ())
        with self.assertRaisesRegex(ValueError, "Unknown key"):
            self.input.bind_action("unknown", "not-a-real-key")
        with self.assertRaisesRegex(TypeError, "iterable"):
            self.input.bind_action("bad", None)
        self.input.bind_action("jump", pygame.K_SPACE)
        self.assertTrue(self.input.unbind_action("jump"))
        self.assertFalse(self.input.unbind_action("jump"))
        with self.assertRaisesRegex(KeyError, "not bound"):
            self.input.is_action_down("jump")

    def test_mouse_motion_position_relative_delta_and_frame_reset(self):
        self.input.begin_frame()
        self.input.process_event(
            pygame.event.Event(pygame.MOUSEMOTION, pos=(40, 60), rel=(4, -2), buttons=(0, 0, 0))
        )
        self.input.process_event(
            pygame.event.Event(pygame.MOUSEMOTION, pos=(50, 55), rel=(10, -5), buttons=(0, 0, 0))
        )
        self.assertEqual(self.input.mouse_position, (50, 55))
        self.assertEqual(self.input.mouse_delta, (14, -7))
        self.input.begin_frame()
        self.assertEqual(self.input.mouse_delta, (0, 0))
        self.assertEqual(self.input.mouse_position, (50, 55))

    def test_mouse_button_edges_wheel_and_legacy_wheel_buttons(self):
        self.input.begin_frame()
        self.input.process_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(12, 14))
        )
        self.assertTrue(self.input.is_mouse_button_down(1))
        self.assertTrue(self.input.was_mouse_button_pressed(1))
        self.input.process_event(
            pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(12, 14))
        )
        self.assertFalse(self.input.is_mouse_button_down(1))
        self.assertTrue(self.input.was_mouse_button_released(1))

        self.input.process_event(pygame.event.Event(pygame.MOUSEWHEEL, x=1, y=2, flipped=False))
        self.input.process_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1, flipped=True))
        self.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=4, pos=(1, 2)))
        self.assertEqual(self.input.mouse_wheel, (1, 2))
        self.input.begin_frame()
        self.assertEqual(self.input.mouse_wheel, (0, 0))
        self.assertFalse(self.input.is_mouse_button_down(4))

    def test_focus_loss_releases_held_keyboard_and_mouse_buttons(self):
        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(0, 0)))
        self.input.begin_frame()
        self.input.process_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertFalse(self.input.is_key_down(pygame.K_SPACE))
        self.assertTrue(self.input.was_key_released(pygame.K_SPACE))
        self.assertFalse(self.input.is_mouse_button_down(1))
        self.assertTrue(self.input.was_mouse_button_released(1))

    def test_callbacks_are_unique_removable_and_called_once_per_event(self):
        seen = []
        callback = seen.append
        self.input.add_event_listener(callback)
        with self.assertRaisesRegex(ValueError, "already registered"):
            self.input.add_event_listener(callback)
        normalized = self.input.process_event(pygame.event.Event(pygame.QUIT))
        self.assertEqual(seen, [normalized])
        self.assertTrue(self.input.remove_event_listener(callback))
        self.assertFalse(self.input.remove_event_listener(callback))

    def test_engine_processes_each_pygame_event_once_before_user_callback(self):
        with Engine(EngineSettings(width=40, height=40)) as engine:
            order = []
            engine.input.add_event_listener(lambda event: order.append(("input", event.kind)))
            native = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w, repeat=False)
            callbacks = []
            with patch("pygame.event.get", return_value=[native]):
                engine.run(
                    update=lambda _: order.append(("update", engine.input.was_key_pressed("w"))),
                    on_event=lambda event: callbacks.append(event),
                    max_frames=1,
                )
            self.assertEqual(order, [("input", "key_down"), ("update", True)])
            self.assertEqual(len(callbacks), 1)
            self.assertEqual(callbacks[0].kind, "other")
        self.assertTrue(engine.input.is_key_down("w"))

    def test_engine_clears_input_edges_before_each_event_batch(self):
        key_down = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w, repeat=False)
        states = []
        with Engine(EngineSettings(width=40, height=40)) as engine:
            with patch("pygame.event.get", side_effect=[[key_down], []]):
                engine.run(
                    update=lambda _: states.append(
                        (
                            engine.input.was_key_pressed("w"),
                            engine.input.is_key_held("w"),
                        )
                    ),
                    max_frames=2,
                )
        self.assertEqual(states, [(True, True), (False, True)])


if __name__ == "__main__":
    unittest.main()
