from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from star_engine.errors import EngineError
from star_engine.input.input_manager import InputManager
from star_engine.scene.component import Component
from star_engine.scene.game_object import GameObject
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    from star_engine.physics.rigid_body import RigidBody2D


def _finite(value: int | float, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _positive(value: int | float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def _action(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("action must be a non-empty string")
    return value.strip()


def _xy(
    value: tuple[int | float, int | float, int | float, int | float],
    name: str,
) -> tuple[float, float, float, float]:
    if not isinstance(value, tuple) or len(value) != 4:
        raise TypeError(f"{name} must be an (x, y, width, height) tuple")
    x, y, width, height = (_finite(part, name) for part in value)
    if width <= 0 or height <= 0:
        raise ValueError(f"{name} width and height must be positive")
    return x, y, width, height


def _unit(vector: Vector2) -> Vector2:
    length = math.hypot(vector.x, vector.y)
    return Vector2() if length == 0 else vector / length


def _validate_target(target: GameObject | None) -> None:
    if target is None:
        return
    if not isinstance(target, GameObject):
        raise TypeError("target must be a GameObject or None")


def _move_towards(current: Vector2, target: Vector2, distance: float) -> Vector2:
    delta = target - current
    length = math.hypot(delta.x, delta.y)
    if length <= distance or length == 0:
        return target
    return current + delta * (distance / length)


class VelocityMover(Component):
    """Move a transform by a constant world-space velocity."""

    def __init__(self, velocity: VectorLike = (0, 0)) -> None:
        super().__init__()
        self.velocity = Vector2.coerce(velocity, "velocity")

    def on_update(self, delta_time: float) -> None:
        self.game_object.transform.world_position = (
            self.game_object.transform.world_position + self.velocity * delta_time
        )


class RotateOverTime(Component):
    """Rotate the owning object at a fixed angular speed in degrees per second."""

    def __init__(self, degrees_per_second: int | float = 90) -> None:
        super().__init__()
        self.degrees_per_second = _finite(degrees_per_second, "degrees_per_second")

    def on_update(self, delta_time: float) -> None:
        transform = self.game_object.transform
        transform.world_rotation += self.degrees_per_second * delta_time


class ScaleOverTime(Component):
    """Interpolate scale between two values, optionally looping or ping-ponging."""

    def __init__(
        self,
        start: VectorLike,
        end: VectorLike,
        duration: int | float,
        *,
        loop: bool = False,
        ping_pong: bool = False,
    ) -> None:
        super().__init__()
        self.start = Vector2.coerce(start, "start")
        self.end = Vector2.coerce(end, "end")
        self.duration = _positive(duration, "duration")
        if type(loop) is not bool or type(ping_pong) is not bool:
            raise TypeError("loop and ping_pong must be booleans")
        self.loop = loop
        self.ping_pong = ping_pong
        self.elapsed = 0.0
        self._direction = 1.0

    def on_update(self, delta_time: float) -> None:
        self.elapsed += delta_time * self._direction
        if self.elapsed >= self.duration or self.elapsed <= 0:
            if self.ping_pong:
                self.elapsed = min(self.duration, max(0.0, self.elapsed))
                self._direction *= -1
            elif self.loop:
                self.elapsed %= self.duration
            else:
                self.elapsed = min(self.duration, max(0.0, self.elapsed))
        amount = self.elapsed / self.duration
        self.game_object.transform.scale = self.start + (self.end - self.start) * amount


class OscillatePosition(Component):
    """Move around the starting position using independent sine-wave axes."""

    def __init__(
        self,
        amplitude: VectorLike,
        *,
        frequency: int | float = 1,
        phase: int | float = 0,
    ) -> None:
        super().__init__()
        self.amplitude = Vector2.coerce(amplitude, "amplitude")
        self.frequency = _positive(frequency, "frequency")
        self.phase = _finite(phase, "phase")
        self.elapsed = 0.0
        self._origin: Vector2 | None = None

    def on_start(self) -> None:
        self._origin = self.game_object.transform.world_position

    def on_update(self, delta_time: float) -> None:
        if self._origin is None:
            self._origin = self.game_object.transform.world_position
        self.elapsed += delta_time
        angle = math.tau * self.frequency * self.elapsed + self.phase
        self.game_object.transform.world_position = self._origin + Vector2(
            self.amplitude.x * math.sin(angle),
            self.amplitude.y * math.sin(angle),
        )


class OscillateRotation(Component):
    """Apply a sinusoidal rotation around the rotation captured at scene start."""

    def __init__(
        self,
        amplitude: int | float = 15,
        *,
        frequency: int | float = 1,
        phase: int | float = 0,
    ) -> None:
        super().__init__()
        self.amplitude = _finite(amplitude, "amplitude")
        self.frequency = _positive(frequency, "frequency")
        self.phase = _finite(phase, "phase")
        self.elapsed = 0.0
        self._origin = 0.0

    def on_start(self) -> None:
        self._origin = self.game_object.transform.world_rotation

    def on_update(self, delta_time: float) -> None:
        self.elapsed += delta_time
        self.game_object.transform.world_rotation = self._origin + self.amplitude * math.sin(
            math.tau * self.frequency * self.elapsed + self.phase
        )


class FollowTarget(Component):
    """Follow a target object with a world offset and exponential smoothing."""

    def __init__(
        self,
        target: GameObject | None,
        *,
        offset: VectorLike = (0, 0),
        smoothing: int | float = 0,
    ) -> None:
        super().__init__()
        _validate_target(target)
        self.target = target
        self.offset = Vector2.coerce(offset, "offset")
        self.smoothing = _finite(smoothing, "smoothing")
        if self.smoothing < 0:
            raise ValueError("smoothing must be non-negative")

    def on_update(self, delta_time: float) -> None:
        if self.target is not None and self.target.destroyed:
            self.target = None
            return
        if self.target is None:
            return
        destination = self.target.transform.world_position + self.offset
        if self.smoothing == 0:
            self.game_object.transform.world_position = destination
            return
        amount = 1 - math.exp(-delta_time / self.smoothing)
        current = self.game_object.transform.world_position
        self.game_object.transform.world_position = current + (destination - current) * amount


class MoveToTarget(Component):
    """Move toward a target at a bounded speed and stop inside an arrival radius."""

    def __init__(
        self,
        target: GameObject | None,
        speed: int | float,
        *,
        arrival_radius: int | float = 0,
    ) -> None:
        super().__init__()
        _validate_target(target)
        self.target = target
        self.speed = _positive(speed, "speed")
        self.arrival_radius = _finite(arrival_radius, "arrival_radius")
        if self.arrival_radius < 0:
            raise ValueError("arrival_radius must be non-negative")
        self.arrived = False

    def on_update(self, delta_time: float) -> None:
        if self.target is None or self.target.destroyed:
            self.arrived = False
            return
        current = self.game_object.transform.world_position
        target = self.target.transform.world_position
        distance = math.hypot(target.x - current.x, target.y - current.y)
        self.arrived = distance <= self.arrival_radius
        if not self.arrived:
            self.game_object.transform.world_position = _move_towards(
                current, target, self.speed * delta_time
            )


class LookAtTarget(Component):
    """Set world rotation to point the positive X axis toward another object."""

    def __init__(self, target: GameObject | None, *, angle_offset: int | float = 0) -> None:
        super().__init__()
        _validate_target(target)
        self.target = target
        self.angle_offset = _finite(angle_offset, "angle_offset")

    def on_update(self, delta_time: float) -> None:
        if self.target is None or self.target.destroyed:
            return
        delta = self.target.transform.world_position - self.game_object.transform.world_position
        if delta.x == 0 and delta.y == 0:
            return
        self.game_object.transform.world_rotation = (
            math.degrees(math.atan2(delta.y, delta.x)) + self.angle_offset
        )


class WaypointMover(Component):
    """Move through a sequence of world-space points, looping when requested."""

    def __init__(
        self,
        waypoints: Sequence[VectorLike],
        speed: int | float,
        *,
        loop: bool = True,
        arrival_radius: int | float = 1,
    ) -> None:
        super().__init__()
        if not isinstance(waypoints, Sequence) or isinstance(waypoints, (str, bytes)) or not waypoints:
            raise ValueError("waypoints must contain at least one position")
        self.waypoints = tuple(Vector2.coerce(point, "waypoint") for point in waypoints)
        self.speed = _positive(speed, "speed")
        self.arrival_radius = _positive(arrival_radius, "arrival_radius")
        if type(loop) is not bool:
            raise TypeError("loop must be a boolean")
        self.loop = loop
        self.index = 0
        self.finished = False

    def on_update(self, delta_time: float) -> None:
        if self.finished:
            return
        current = self.game_object.transform.world_position
        target = self.waypoints[self.index]
        next_position = _move_towards(current, target, self.speed * delta_time)
        self.game_object.transform.world_position = next_position
        if math.hypot(target.x - next_position.x, target.y - next_position.y) <= self.arrival_radius:
            self.index += 1
            if self.index >= len(self.waypoints):
                if self.loop:
                    self.index = 0
                else:
                    self.index = len(self.waypoints) - 1
                    self.finished = True


class WrapWithinBounds(Component):
    """Wrap the object's position to the opposite edge of a world rectangle."""

    def __init__(self, bounds: tuple[int | float, int | float, int | float, int | float]) -> None:
        super().__init__()
        self.bounds = _xy(bounds, "bounds")

    def on_update(self, delta_time: float) -> None:
        x, y, width, height = self.bounds
        point = self.game_object.transform.world_position
        self.game_object.transform.world_position = (
            x + (point.x - x) % width,
            y + (point.y - y) % height,
        )


class ClampWithinBounds(Component):
    """Keep the object's world position inside a rectangle."""

    def __init__(self, bounds: tuple[int | float, int | float, int | float, int | float]) -> None:
        super().__init__()
        self.bounds = _xy(bounds, "bounds")

    def on_update(self, delta_time: float) -> None:
        x, y, width, height = self.bounds
        point = self.game_object.transform.world_position
        self.game_object.transform.world_position = (
            min(x + width, max(x, point.x)),
            min(y + height, max(y, point.y)),
        )


class InputMover(Component):
    """Move from named InputManager actions, normalized to avoid diagonal speed boosts."""

    def __init__(
        self,
        input_manager: InputManager,
        speed: int | float,
        *,
        left: str = "left",
        right: str = "right",
        up: str = "up",
        down: str = "down",
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        self.input = input_manager
        self.speed = _positive(speed, "speed")
        self.actions = tuple(_action(name) for name in (left, right, up, down))

    def on_update(self, delta_time: float) -> None:
        left, right, up, down = (self.input.is_action_down(name) for name in self.actions)
        direction = _unit(Vector2(float(right) - float(left), float(down) - float(up)))
        self.game_object.transform.world_position += direction * (self.speed * delta_time)


class DashController(Component):
    """Apply a timed rigid-body dash when an input action is pressed."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        speed: int | float,
        duration: int | float,
        *,
        direction: VectorLike = (1, 0),
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        self.input = input_manager
        self.action = _action(action)
        self.speed = _positive(speed, "speed")
        self.duration = _positive(duration, "duration")
        self.direction = _unit(Vector2.coerce(direction, "direction"))
        if self.direction == Vector2():
            raise ValueError("direction must not be zero")
        self.elapsed = 0.0
        self._body: RigidBody2D | None = None
        self._previous_velocity = Vector2()
        self.dashing = False

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        self._body = self.game_object.get_component(RigidBody2D)
        if self._body is None:
            raise EngineError("DashController requires a RigidBody2D")

    def on_update(self, delta_time: float) -> None:
        if self._body is None:
            return
        if not self.dashing and self.input.was_action_pressed(self.action):
            self._previous_velocity = self._body.velocity
            self._body.velocity = self.direction * self.speed
            self.elapsed = 0
            self.dashing = True
        if self.dashing:
            self.elapsed += delta_time
            if self.elapsed >= self.duration:
                self._body.velocity = self._previous_velocity
                self.dashing = False


class JumpController(Component):
    """Apply a rigid-body jump impulse while an optional grounded predicate is true."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        impulse: VectorLike = (0, -300),
        *,
        grounded: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if grounded is not None and not callable(grounded):
            raise TypeError("grounded must be callable or None")
        self.input = input_manager
        self.action = _action(action)
        self.impulse = Vector2.coerce(impulse, "impulse")
        self.grounded = grounded
        self._body = None

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        self._body = self.game_object.get_component(RigidBody2D)
        if self._body is None:
            raise EngineError("JumpController requires a RigidBody2D")

    def on_update(self, delta_time: float) -> None:
        if (
            self._body is not None
            and self.input.was_action_pressed(self.action)
            and (self.grounded is None or self.grounded())
        ):
            self._body.apply_impulse(self.impulse)


class MouseAim(Component):
    """Rotate toward the mouse after converting its screen coordinate through a camera."""

    def __init__(self, input_manager: InputManager, camera) -> None:
        super().__init__()
        from star_engine.graphics.camera import Camera2D

        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D")
        self.input = input_manager
        self.camera = camera

    def on_update(self, delta_time: float) -> None:
        mouse_world = self.camera.screen_to_world(self.input.mouse_position)
        delta = mouse_world - self.game_object.transform.world_position
        if delta.x or delta.y:
            self.game_object.transform.world_rotation = math.degrees(math.atan2(delta.y, delta.x))


class MouseFollower(Component):
    """Set world position to the current mouse position projected through a camera."""

    def __init__(self, input_manager: InputManager, camera, *, smoothing: int | float = 0) -> None:
        super().__init__()
        from star_engine.graphics.camera import Camera2D

        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(camera, Camera2D):
            raise TypeError("camera must be a Camera2D")
        self.input = input_manager
        self.camera = camera
        self.smoothing = _finite(smoothing, "smoothing")
        if self.smoothing < 0:
            raise ValueError("smoothing must be non-negative")

    def on_update(self, delta_time: float) -> None:
        target = self.camera.screen_to_world(self.input.mouse_position)
        if self.smoothing == 0:
            self.game_object.transform.world_position = target
        else:
            amount = 1 - math.exp(-delta_time / self.smoothing)
            current = self.game_object.transform.world_position
            self.game_object.transform.world_position = current + (target - current) * amount


class TeleportOnAction(Component):
    """Teleport the owning object to a configured world-space destination on an action press."""

    def __init__(
        self,
        input_manager: InputManager,
        action: str,
        destination: VectorLike,
    ) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        self.input = input_manager
        self.action = _action(action)
        self.destination = Vector2.coerce(destination, "destination")

    def on_update(self, delta_time: float) -> None:
        if self.input.was_action_pressed(self.action):
            self.game_object.transform.world_position = self.destination
