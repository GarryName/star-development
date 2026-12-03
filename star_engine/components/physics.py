from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

from star_engine.errors import EngineError
from star_engine.input.input_manager import InputManager
from star_engine.physics.events import CollisionEvent, CollisionPhase, PhysicsHit
from star_engine.scene.component import Component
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


def _phase(value: CollisionPhase | str) -> CollisionPhase:
    try:
        return value if isinstance(value, CollisionPhase) else CollisionPhase(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Unknown collision phase {value!r}") from exc


def _other_object_id(event: CollisionEvent, game_object_id: str) -> str | None:
    if event.object_a_id == game_object_id:
        return event.object_b_id
    if event.object_b_id == game_object_id:
        return event.object_a_id
    return None


class ConstantForce(Component):
    """Apply a constant force to a required RigidBody2D each update."""

    def __init__(self, force: VectorLike) -> None:
        super().__init__()
        self.force = Vector2.coerce(force, "force")
        self._body: RigidBody2D | None = None

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        self._body = self.game_object.get_component(RigidBody2D)
        if self._body is None:
            raise EngineError("ConstantForce requires a RigidBody2D")

    def on_update(self, delta_time: float) -> None:
        if self._body is not None and (self.force.x or self.force.y):
            self._body.apply_force(self.force)


class ImpulseOnAction(Component):
    """Apply a one-shot physics impulse when an InputManager action is pressed."""

    def __init__(self, input_manager: InputManager, action: str, impulse: VectorLike) -> None:
        super().__init__()
        if not isinstance(input_manager, InputManager):
            raise TypeError("input_manager must be an InputManager")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        self.input = input_manager
        self.action = action.strip()
        self.impulse = Vector2.coerce(impulse, "impulse")
        self._body: RigidBody2D | None = None

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        self._body = self.game_object.get_component(RigidBody2D)
        if self._body is None:
            raise EngineError("ImpulseOnAction requires a RigidBody2D")

    def on_update(self, delta_time: float) -> None:
        if self._body is not None and self.input.was_action_pressed(self.action):
            self._body.apply_impulse(self.impulse)


class VelocityDamping(Component):
    """Apply exponential linear and angular damping to a rigid body."""

    def __init__(
        self,
        linear: int | float = 0,
        angular: int | float = 0,
    ) -> None:
        super().__init__()
        self.linear = _finite(linear, "linear")
        self.angular = _finite(angular, "angular")
        if self.linear < 0 or self.angular < 0:
            raise ValueError("damping values must be non-negative")
        self._body: RigidBody2D | None = None

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        self._body = self.game_object.get_component(RigidBody2D)
        if self._body is None:
            raise EngineError("VelocityDamping requires a RigidBody2D")

    def on_update(self, delta_time: float) -> None:
        if self._body is None:
            return
        self._body.velocity = self._body.velocity * math.exp(-self.linear * delta_time)
        self._body.angular_velocity *= math.exp(-self.angular * delta_time)


class GroundSensor(Component):
    """Raycast downward from an object and expose the nearest non-self hit."""

    def __init__(
        self,
        distance: int | float = 4,
        *,
        direction: VectorLike = (0, 1),
    ) -> None:
        super().__init__()
        self.distance = _positive(distance, "distance")
        self.direction = Vector2.coerce(direction, "direction")
        length = math.hypot(self.direction.x, self.direction.y)
        if length == 0:
            raise ValueError("direction must not be zero")
        self.direction = self.direction / length
        self.is_grounded = False
        self.hit: PhysicsHit | None = None

    def on_update(self, delta_time: float) -> None:
        scene = self.game_object.scene
        if scene is None or not scene.has_physics_world:
            self.is_grounded = False
            self.hit = None
            return
        start = self.game_object.transform.world_position
        end = start + self.direction * self.distance
        hits = scene.physics_world.raycast(start, end)
        self.hit = next((hit for hit in hits if hit.object_id != self.game_object.id), None)
        self.is_grounded = self.hit is not None


class CollisionCounter(Component):
    """Count collisions and trigger overlaps for the owning object."""

    def __init__(self, phase: CollisionPhase | str = CollisionPhase.BEGIN) -> None:
        super().__init__()
        self.phase = _phase(phase)
        self.count = 0
        self.last_event: CollisionEvent | None = None
        self._token: int | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            raise EngineError("CollisionCounter must belong to a scene")
        self._token = scene.physics_world.subscribe(self.phase, self._record)

    def _record(self, event: CollisionEvent) -> None:
        if (
            self.enabled
            and self._game_object is not None
            and _other_object_id(event, self.game_object.id) is not None
        ):
            self.count += 1
            self.last_event = event

    def on_destroy(self) -> None:
        if self._token is not None and self._game_object is not None:
            scene = self._game_object.scene
            if scene is not None and scene.has_physics_world:
                scene.physics_world.unsubscribe(self._token)
        self._token = None


class CollisionListener(Component):
    """Forward matching collision phases to a callback with the complete event."""

    def __init__(
        self,
        callback: Callable[[CollisionEvent], None],
        *,
        phase: CollisionPhase | str = CollisionPhase.BEGIN,
        other_object_id: str | None = None,
    ) -> None:
        super().__init__()
        if not callable(callback):
            raise TypeError("callback must be callable")
        if other_object_id is not None and not isinstance(other_object_id, str):
            raise TypeError("other_object_id must be a string or None")
        self.callback = callback
        self.phase = _phase(phase)
        self.other_object_id = other_object_id
        self._token: int | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            raise EngineError("CollisionListener must belong to a scene")
        self._token = scene.physics_world.subscribe(self.phase, self._dispatch)

    def _dispatch(self, event: CollisionEvent) -> None:
        if not self.enabled or self._game_object is None:
            return
        other = _other_object_id(event, self.game_object.id)
        if other is not None and (self.other_object_id is None or other == self.other_object_id):
            self.callback(event)

    def on_destroy(self) -> None:
        if self._token is not None and self._game_object is not None:
            scene = self._game_object.scene
            if scene is not None and scene.has_physics_world:
                scene.physics_world.unsubscribe(self._token)
        self._token = None


class DestroyOnContact(Component):
    """Destroy the owner after a matching collision or trigger-entry event."""

    def __init__(
        self,
        phase: CollisionPhase | str = CollisionPhase.BEGIN,
        *,
        other_object_id: str | None = None,
        recursive: bool = True,
    ) -> None:
        super().__init__()
        self.phase = _phase(phase)
        if other_object_id is not None and not isinstance(other_object_id, str):
            raise TypeError("other_object_id must be a string or None")
        if type(recursive) is not bool:
            raise TypeError("recursive must be a boolean")
        self.other_object_id = other_object_id
        self.recursive = recursive
        self._token: int | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            raise EngineError("DestroyOnContact must belong to a scene")
        self._token = scene.physics_world.subscribe(self.phase, self._on_contact)

    def _on_contact(self, event: CollisionEvent) -> None:
        if not self.enabled or self._game_object is None:
            return
        if _other_object_id(event, self.game_object.id) is None:
            return
        other_id = _other_object_id(event, self.game_object.id)
        if self.other_object_id is not None and other_id != self.other_object_id:
            return
        scene = self.game_object.scene
        if scene is not None:
            target = self.game_object
            scene.physics_world.defer(lambda: target.destroy(recursive=self.recursive))

    def on_destroy(self) -> None:
        if self._token is not None and self._game_object is not None:
            scene = self._game_object.scene
            if scene is not None and scene.has_physics_world:
                scene.physics_world.unsubscribe(self._token)
        self._token = None


class Health(Component):
    """Store hit points and notify subscribers exactly once when depleted."""

    def __init__(self, maximum: int | float = 100, *, current: int | float | None = None) -> None:
        super().__init__()
        self._maximum = _positive(maximum, "maximum")
        self._current = self._maximum if current is None else _finite(current, "current")
        if not 0 <= self._current <= self._maximum:
            raise ValueError("current must be between zero and maximum")
        self._death_listeners: list[Callable[[Health], None]] = []
        self._dead = self._current == 0

    @property
    def maximum(self) -> float:
        return self._maximum

    @property
    def current(self) -> float:
        return self._current

    @property
    def dead(self) -> bool:
        return self._dead

    def subscribe_death(self, callback: Callable[[Health], None]) -> None:
        if not callable(callback):
            raise TypeError("callback must be callable")
        if callback in self._death_listeners:
            raise ValueError("death callback is already subscribed")
        self._death_listeners.append(callback)

    def unsubscribe_death(self, callback: Callable[[Health], None]) -> bool:
        try:
            self._death_listeners.remove(callback)
        except ValueError:
            return False
        return True

    def damage(self, amount: int | float) -> float:
        value = _finite(amount, "amount")
        if value < 0:
            raise ValueError("damage amount must be non-negative")
        if self._dead or value == 0:
            return self.current
        self._current = max(0.0, self._current - value)
        if self._current == 0:
            self._dead = True
            for callback in tuple(self._death_listeners):
                callback(self)
        return self._current

    def heal(self, amount: int | float) -> float:
        value = _finite(amount, "amount")
        if value < 0:
            raise ValueError("healing amount must be non-negative")
        if value:
            self._current = min(self.maximum, self.current + value)
            if self._current > 0:
                self._dead = False
        return self._current

    def revive(self, value: int | float | None = None) -> None:
        restored = self.maximum if value is None else _finite(value, "value")
        if not 0 < restored <= self.maximum:
            raise ValueError("revive value must be greater than zero and at most maximum")
        self._current = restored
        self._dead = False


class DamageOnContact(Component):
    """Damage another object's Health component on collision or trigger entry."""

    def __init__(
        self,
        amount: int | float,
        *,
        phase: CollisionPhase | str = CollisionPhase.BEGIN,
        other_object_id: str | None = None,
    ) -> None:
        super().__init__()
        self.amount = _positive(amount, "amount")
        self.phase = _phase(phase)
        if other_object_id is not None and not isinstance(other_object_id, str):
            raise TypeError("other_object_id must be a string or None")
        self.other_object_id = other_object_id
        self._token: int | None = None

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            raise EngineError("DamageOnContact must belong to a scene")
        self._token = scene.physics_world.subscribe(self.phase, self._damage_other)

    def _damage_other(self, event: CollisionEvent) -> None:
        if not self.enabled or self._game_object is None:
            return
        other_id = _other_object_id(event, self.game_object.id)
        if other_id is None or (
            self.other_object_id is not None and other_id != self.other_object_id
        ):
            return
        scene = self.game_object.scene
        other = scene.get_object(other_id) if scene is not None else None
        health = other.get_component(Health) if other is not None else None
        if scene is None or health is None:
            return

        def apply_damage() -> None:
            if not self.enabled or scene.get_object(other_id) is not other:
                return
            current_health = other.get_component(Health)
            guard = other.get_component(Invulnerability)
            if current_health is health and (guard is None or not guard.active):
                health.damage(self.amount)

        scene.physics_world.defer(apply_damage)

    def on_destroy(self) -> None:
        if self._token is not None and self._game_object is not None:
            scene = self._game_object.scene
            if scene is not None and scene.has_physics_world:
                scene.physics_world.unsubscribe(self._token)
        self._token = None


class Invulnerability(Component):
    """Provide a timed invulnerability window that damage behaviors can query."""

    def __init__(self, duration: int | float = 1) -> None:
        super().__init__()
        self.duration = _positive(duration, "duration")
        self.remaining = 0.0

    @property
    def active(self) -> bool:
        return self.remaining > 0

    def activate(self, duration: int | float | None = None) -> None:
        self.remaining = self.duration if duration is None else _positive(duration, "duration")

    def on_update(self, delta_time: float) -> None:
        self.remaining = max(0.0, self.remaining - delta_time)


class RespawnPoint(Component):
    """Capture and update a world-space checkpoint for respawn behaviors."""

    def __init__(self, position: VectorLike | None = None) -> None:
        super().__init__()
        self.position = None if position is None else Vector2.coerce(position, "position")

    def on_start(self) -> None:
        if self.position is None:
            self.position = self.game_object.transform.world_position

    def set_checkpoint(self, position: VectorLike | None = None) -> None:
        self.position = (
            self.game_object.transform.world_position
            if position is None
            else Vector2.coerce(position, "position")
        )


class RespawnOnDeath(Component):
    """Restore the owner at its RespawnPoint and revive its Health after death."""

    def __init__(self, *, health: float | None = None) -> None:
        super().__init__()
        if health is not None and _finite(health, "health") <= 0:
            raise ValueError("health must be positive or None")
        self.health = health
        self._health_component: Health | None = None
        self._spawn_position = Vector2()

    def on_start(self) -> None:
        self._spawn_position = self.game_object.transform.world_position
        self._health_component = self.game_object.get_component(Health)
        if self._health_component is None:
            raise EngineError("RespawnOnDeath requires a Health component")

    def on_update(self, delta_time: float) -> None:
        if self._health_component is not None and self._health_component.dead:
            self._respawn(self._health_component)

    def _respawn(self, health: Health) -> None:
        checkpoint = self.game_object.get_component(RespawnPoint)
        position = checkpoint.position if checkpoint is not None else self._spawn_position
        if position is not None:
            self.game_object.transform.world_position = position
        health.revive(self.health)
        from star_engine.physics.rigid_body import RigidBody2D

        body = self.game_object.get_component(RigidBody2D)
        if body is not None:
            body.velocity = Vector2()
            body.angular_velocity = 0

    def on_destroy(self) -> None:
        self._health_component = None
