from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

import pygame

InputKey = int | str
InputCallback = Callable[["InputEvent"], None]


@dataclass(frozen=True, slots=True)
class InputEvent:
    """A normalized event processed once by the engine's input manager."""

    kind: str
    native_event: pygame.event.Event


def _key_code(key: InputKey) -> int:
    if type(key) is int:
        if key < 0:
            raise ValueError("Pygame key code cannot be negative")
        return key
    if not isinstance(key, str) or not key.strip():
        raise TypeError("Key must be a Pygame key code or non-empty key name")
    normalized = key.strip().lower()
    if len(normalized) == 1 and normalized.isascii() and normalized.isalnum():
        return ord(normalized)
    constant_name = normalized.upper().replace(" ", "").replace("-", "").replace("_", "")
    aliases = {
        "ENTER": "RETURN",
        "ESC": "ESCAPE",
        "DEL": "DELETE",
        "LEFTSHIFT": "LSHIFT",
        "RIGHTSHIFT": "RSHIFT",
        "LEFTCTRL": "LCTRL",
        "RIGHTCTRL": "RCTRL",
        "LEFTALT": "LALT",
        "RIGHTALT": "RALT",
    }
    constant_name = aliases.get(constant_name, constant_name)
    constant = getattr(pygame, f"K_{constant_name}", None)
    if type(constant) is int:
        return constant
    if normalized.replace(" ", "").replace("-", "").replace("_", "").isalnum():
        raise ValueError(f"Unknown key name {key!r}")
    try:
        return pygame.key.key_code(normalized)
    except (ValueError, pygame.error) as exc:
        raise ValueError(f"Unknown key name {key!r}") from exc


class InputManager:
    """Event-driven keyboard, mouse, action mapping, and input callbacks."""

    def __init__(self) -> None:
        self._keys_down: set[int] = set()
        self._keys_pressed: set[int] = set()
        self._keys_released: set[int] = set()
        self._buttons_down: set[int] = set()
        self._buttons_pressed: set[int] = set()
        self._buttons_released: set[int] = set()
        self._mouse_position = (0, 0)
        self._mouse_delta = (0, 0)
        self._mouse_wheel = (0, 0)
        self._actions: dict[str, frozenset[int]] = {}
        self._previous_actions_down: set[str] = set()
        self._actions_pressed: set[str] = set()
        self._actions_released: set[str] = set()
        self._listeners: list[InputCallback] = []

    @property
    def mouse_position(self) -> tuple[int, int]:
        return self._mouse_position

    @property
    def mouse_delta(self) -> tuple[int, int]:
        return self._mouse_delta

    @property
    def mouse_wheel(self) -> tuple[int, int]:
        return self._mouse_wheel

    @property
    def keys_down(self) -> frozenset[int]:
        return frozenset(self._keys_down)

    @property
    def mouse_buttons_down(self) -> frozenset[int]:
        return frozenset(self._buttons_down)

    def begin_frame(self) -> None:
        """Clear per-frame edges and deltas before polling the next event batch."""
        self._previous_actions_down = {
            name for name, keys in self._actions.items() if not keys.isdisjoint(self._keys_down)
        }
        self._keys_pressed.clear()
        self._keys_released.clear()
        self._buttons_pressed.clear()
        self._buttons_released.clear()
        self._actions_pressed.clear()
        self._actions_released.clear()
        self._mouse_delta = (0, 0)
        self._mouse_wheel = (0, 0)

    def process_event(self, event: pygame.event.Event) -> InputEvent:
        """Apply one polled Pygame event and notify input listeners once."""
        actions_before = {
            name for name, keys in self._actions.items() if not keys.isdisjoint(self._keys_down)
        }
        kind = self._apply_event(event)
        actions_after = {
            name for name, keys in self._actions.items() if not keys.isdisjoint(self._keys_down)
        }
        self._actions_pressed.update(actions_after - actions_before)
        self._actions_released.update(actions_before - actions_after)
        normalized = InputEvent(kind, event)
        for callback in tuple(self._listeners):
            callback(normalized)
        return normalized

    def add_event_listener(self, callback: InputCallback) -> None:
        if not callable(callback):
            raise TypeError("Input event listener must be callable")
        if callback in self._listeners:
            raise ValueError("Input event listener is already registered")
        self._listeners.append(callback)

    def remove_event_listener(self, callback: InputCallback) -> bool:
        try:
            self._listeners.remove(callback)
        except ValueError:
            return False
        return True

    def bind_action(self, name: str, keys: InputKey | Iterable[InputKey]) -> None:
        name = self._normalize_action_name(name)
        if isinstance(keys, (str, int)):
            keys = (keys,)
        try:
            keys = tuple(keys)
        except TypeError as exc:
            raise TypeError("Action keys must be a key or iterable of keys") from exc
        key_codes = frozenset(_key_code(key) for key in keys)
        if not key_codes:
            raise ValueError("An input action must have at least one key")
        self._actions[name] = key_codes

    def unbind_action(self, name: str) -> bool:
        name = self._normalize_action_name(name)
        self._previous_actions_down.discard(name)
        return self._actions.pop(name, None) is not None

    def is_key_down(self, key: InputKey) -> bool:
        return _key_code(key) in self._keys_down

    def is_key_held(self, key: InputKey) -> bool:
        return self.is_key_down(key)

    def was_key_pressed(self, key: InputKey) -> bool:
        return _key_code(key) in self._keys_pressed

    def was_key_released(self, key: InputKey) -> bool:
        return _key_code(key) in self._keys_released

    def is_action_down(self, name: str) -> bool:
        return bool(self._action_keys(name) & self._keys_down)

    def was_action_pressed(self, name: str) -> bool:
        name = self._normalize_action_name(name)
        return (
            name in self._actions_pressed
            or self.is_action_down(name) and name not in self._previous_actions_down
        )

    def was_action_released(self, name: str) -> bool:
        name = self._normalize_action_name(name)
        return (
            name in self._actions_released
            or name in self._previous_actions_down and not self.is_action_down(name)
        )

    def is_mouse_button_down(self, button: int) -> bool:
        self._validate_button(button)
        return button in self._buttons_down

    def was_mouse_button_pressed(self, button: int) -> bool:
        self._validate_button(button)
        return button in self._buttons_pressed

    def was_mouse_button_released(self, button: int) -> bool:
        self._validate_button(button)
        return button in self._buttons_released

    def _apply_event(self, event: pygame.event.Event) -> str:
        event_type = event.type
        if event_type == pygame.KEYDOWN:
            key = int(event.key)
            if key not in self._keys_down:
                self._keys_pressed.add(key)
            self._keys_down.add(key)
            return "key_down"
        if event_type == pygame.KEYUP:
            key = int(event.key)
            if key in self._keys_down:
                self._keys_down.remove(key)
                self._keys_released.add(key)
            return "key_up"
        if event_type == pygame.MOUSEMOTION:
            self._mouse_position = tuple(getattr(event, "pos", self._mouse_position))
            dx, dy = getattr(event, "rel", (0, 0))
            self._mouse_delta = (self._mouse_delta[0] + dx, self._mouse_delta[1] + dy)
            return "mouse_motion"
        if event_type == pygame.MOUSEBUTTONDOWN:
            self._mouse_position = tuple(getattr(event, "pos", self._mouse_position))
            button = int(event.button)
            if button in (4, 5):
                self._accumulate_wheel((0, 1 if button == 4 else -1))
                return "mouse_wheel"
            if button in (6, 7):
                self._accumulate_wheel((1 if button == 6 else -1, 0))
                return "mouse_wheel"
            if button not in self._buttons_down:
                self._buttons_pressed.add(button)
            self._buttons_down.add(button)
            return "mouse_button_down"
        if event_type == pygame.MOUSEBUTTONUP:
            self._mouse_position = tuple(getattr(event, "pos", self._mouse_position))
            button = int(event.button)
            if button not in (4, 5, 6, 7) and button in self._buttons_down:
                self._buttons_down.remove(button)
                self._buttons_released.add(button)
            return "mouse_button_up"
        if event_type == pygame.MOUSEWHEEL:
            direction = -1 if getattr(event, "flipped", False) else 1
            self._accumulate_wheel((direction * int(event.x), direction * int(event.y)))
            return "mouse_wheel"
        if event_type == getattr(pygame, "WINDOWFOCUSLOST", -1):
            self._keys_released.update(self._keys_down)
            self._keys_down.clear()
            self._buttons_released.update(self._buttons_down)
            self._buttons_down.clear()
            return "focus_lost"
        if event_type == getattr(pygame, "WINDOWFOCUSGAINED", -1):
            return "focus_gained"
        return "other"

    def _action_keys(self, name: str) -> frozenset[int]:
        name = self._normalize_action_name(name)
        try:
            return self._actions[name]
        except KeyError as exc:
            raise KeyError(f"Input action {name!r} is not bound") from exc

    @staticmethod
    def _normalize_action_name(name: str) -> str:
        if not isinstance(name, str):
            raise TypeError("Action name must be a string")
        normalized = name.strip()
        if not normalized:
            raise ValueError("Action name must be a non-empty string")
        return normalized

    def _accumulate_wheel(self, delta: tuple[int, int]) -> None:
        self._mouse_wheel = (
            self._mouse_wheel[0] + delta[0],
            self._mouse_wheel[1] + delta[1],
        )

    @staticmethod
    def _validate_button(button: int) -> None:
        if type(button) is not int or button < 1:
            raise ValueError("Mouse button must be a positive integer")
