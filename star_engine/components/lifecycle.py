from __future__ import annotations

import math
from collections.abc import Callable

from star_engine.errors import EngineError
from star_engine.graphics.particles import ParticleConfig, ParticleSystem
from star_engine.input.input_manager import InputManager
from star_engine.scene.component import Component
from star_engine.scene.scene_manager import SceneManager
from star_engine.scene.transform import Vector2


def _finite(value: int | float, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _positive(value: int | float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


class TimedDestroy(Component):
    """Destroy this object after a configurable number of active scene seconds."""

    def __init__(self, lifetime: int | float, *, recursive: bool = True) -> None:
        super().__init__()
        self.lifetime = _positive(lifetime, "lifetime")
        if type(recursive) is not bool:
            raise TypeError("recursive must be a boolean")
        self.recursive = recursive
        self.elapsed = 0.0

    def on_update(self, delta_time: float) -> None:
        self.elapsed += delta_time
        if self.elapsed < self.lifetime:
            return
        self.game_object.destroy(recursive=self.recursive)


class TimerComponent(Component):
    """Run a callback once after a duration, with explicit start, pause, and reset controls."""

    def __init__(
        self,
        duration: int | float,
        callback: Callable[[], None],
        *,
        start_on_attach: bool = True,
    ) -> None:
        super().__init__()
        self.duration = _positive(duration, "duration")
        if not callable(callback):
            raise TypeError("callback must be callable")
        if type(start_on_attach) is not bool:
            raise TypeError("start_on_attach must be a boolean")
        self.callback = callback
        self.elapsed = 0.0
        self.running = start_on_attach
        self.finished = False

    def start(self, *, restart: bool = False) -> None:
        if type(restart) is not bool:
            raise TypeError("restart must be a boolean")
        if restart or self.finished:
            self.elapsed = 0.0
            self.finished = False
        self.running = True

    def pause(self) -> None:
        self.running = False

    def reset(self, *, start: bool = False) -> None:
        if type(start) is not bool:
            raise TypeError("start must be a boolean")
        self.elapsed = 0.0
        self.finished = False
        self.running = start

    def on_update(self, delta_time: float) -> None:
        if not self.running or self.finished:
            return
        self.elapsed = min(self.duration, self.elapsed + delta_time)
        if self.elapsed >= self.duration:
            self.finished = True
            self.running = False
            self.callback()


class Cooldown(Component):
    """Provide a reusable rate limiter that can be consumed by game behaviors."""

    def __init__(self, duration: int | float, *, initially_ready: bool = True) -> None:
        super().__init__()
        self.duration = _positive(duration, "duration")
        if type(initially_ready) is not bool:
            raise TypeError("initially_ready must be a boolean")
        self.remaining = 0.0 if initially_ready else self.duration

    @property
    def ready(self) -> bool:
        return self.remaining <= 0

    def try_consume(self) -> bool:
        if not self.ready:
            return False
        self.remaining = self.duration
        return True

    def on_update(self, delta_time: float) -> None:
        self.remaining = max(0.0, self.remaining - delta_time)


class DestroyOutOfBounds(Component):
    """Destroy this object once its world position exits a configured rectangle."""

    def __init__(
        self,
        bounds: tuple[int | float, int | float, int | float, int | float],
        *,
        recursive: bool = True,
    ) -> None:
        super().__init__()
        if not isinstance(bounds, tuple) or len(bounds) != 4:
            raise TypeError("bounds must be an (x, y, width, height) tuple")
        self.bounds = tuple(_finite(value, "bounds") for value in bounds)
        if self.bounds[2] <= 0 or self.bounds[3] <= 0:
            raise ValueError("bounds width and height must be positive")
        if type(recursive) is not bool:
            raise TypeError("recursive must be a boolean")
        self.recursive = recursive

    def on_update(self, delta_time: float) -> None:
        x, y, width, height = self.bounds
        point = self.game_object.transform.world_position
        if x <= point.x <= x + width and y <= point.y <= y + height:
            return
        self.game_object.destroy(recursive=self.recursive)


class SceneTransitionOnAction(Component):
    """Load a registered scene when a named input action is pressed."""

    def __init__(
        self,
        scene_manager: SceneManager,
        input_manager: InputManager,
        action: str,
        target_scene: str,
    ) -> None:
        super().__init__()
        if not isinstance(scene_manager, SceneManager):
            raise TypeError("scene_manager must be a SceneManager")
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if not isinstance(target_scene, str) or not target_scene.strip():
            raise ValueError("target_scene must be a non-empty string")
        self.scene_manager = scene_manager
        self.input = input_manager
        self.action = action.strip()
        self.target_scene = target_scene.strip()

    def on_update(self, delta_time: float) -> None:
        if self.input.was_action_pressed(self.action):
            if self.scene_manager.get_scene(self.target_scene) is None:
                raise EngineError(f"Unknown target scene {self.target_scene!r}")
            self.scene_manager.load_scene(self.target_scene)


class ParticleBurstOnAction(Component):
    """Emit a configured one-shot burst from an attached ParticleSystem on input."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        config: ParticleConfig,
        count: int,
        *,
        seed: int | None = None,
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if not isinstance(config, ParticleConfig):
            raise TypeError("config must be a ParticleConfig")
        if type(count) is not int or count < 0:
            raise ValueError("count must be a non-negative integer")
        if seed is not None and type(seed) is not int:
            raise TypeError("seed must be an integer or None")
        self.input = input_manager
        self.action = action.strip()
        self.config = config
        self.count = count
        self.seed = seed
        self._system: ParticleSystem | None = None

    def on_start(self) -> None:
        self._system = self.game_object.get_component(ParticleSystem)
        if self._system is None:
            raise EngineError("ParticleBurstOnAction requires a ParticleSystem")

    def on_update(self, delta_time: float) -> None:
        if self._system is not None and self.input.was_action_pressed(self.action):
            self._system.burst(self.config, self.count, seed=self.seed)
