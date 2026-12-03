from __future__ import annotations

from contextlib import contextmanager
from enum import Enum
import math
from typing import TYPE_CHECKING, Iterator

from star_engine.errors import EngineError
from star_engine.scene.component import Component
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    from star_engine.physics.world import PhysicsWorld


class BodyType(str, Enum):
    STATIC = "static"
    DYNAMIC = "dynamic"
    KINEMATIC = "kinematic"


class RigidBody2D(Component):
    """Physics-controlled game-object transform backed by the active scene world."""

    def __init__(
        self,
        body_type: BodyType | str = BodyType.DYNAMIC,
        *,
        mass: int | float = 1.0,
        gravity_scale: int | float = 1.0,
        velocity: VectorLike = (0, 0),
        angular_velocity: int | float = 0.0,
        moment: int | float | None = None,
        active: bool = True,
    ) -> None:
        super().__init__()
        try:
            selected_type = body_type if isinstance(body_type, BodyType) else BodyType(body_type)
        except (ValueError, TypeError) as exc:
            raise ValueError("body_type must be 'static', 'dynamic', or 'kinematic'") from exc
        self._body_type = selected_type
        self._mass = self._positive(mass, "mass") if selected_type is BodyType.DYNAMIC else self._non_negative(mass, "mass")
        self._gravity_scale = self._finite(gravity_scale, "gravity_scale")
        self._velocity = Vector2.coerce(velocity, "velocity")
        self._angular_velocity = self._finite(angular_velocity, "angular_velocity")
        self._moment = None if moment is None else self._positive(moment, "moment")
        if type(active) is not bool:
            raise TypeError("active must be a boolean")
        self._active = active
        self._world: PhysicsWorld | None = None
        self._body = None
        self._shapes: list = []
        self._syncing_transform = False
        self._previous_position = self.game_object.transform.world_position if self._game_object else Vector2()
        self._previous_rotation = 0.0
        self._position = self._previous_position
        self._rotation = 0.0

    @property
    def body_type(self) -> BodyType:
        return self._body_type

    @property
    def mass(self) -> float:
        return self._mass

    @mass.setter
    def mass(self, value: int | float) -> None:
        if self.body_type is not BodyType.DYNAMIC:
            raise EngineError("Mass can only be changed on a dynamic body")
        self._mass = self._positive(value, "mass")
        if self._body is not None:
            self._body.mass = self._mass
            if self._world is not None:
                self._world._recalculate_moment(self)

    @property
    def gravity_scale(self) -> float:
        return self._gravity_scale

    @gravity_scale.setter
    def gravity_scale(self, value: int | float) -> None:
        self._gravity_scale = self._finite(value, "gravity_scale")

    @property
    def active(self) -> bool:
        return self._active

    @active.setter
    def active(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("active must be a boolean")
        if self._active == value:
            return
        self._active = value
        if self._world is not None:
            self._world._set_body_active(self, value)

    @property
    def position(self) -> Vector2:
        if self._body is not None and self._world is not None:
            return self._world.units.to_engine_position(self._body.position)
        return self._position

    @position.setter
    def position(self, value: VectorLike) -> None:
        point = Vector2.coerce(value, "position")
        self._position = point
        self.game_object.transform.world_position = point

    @property
    def rotation(self) -> float:
        if self._body is not None and self._world is not None:
            return self._world.units.to_engine_angle(self._body.angle)
        return self._rotation

    @rotation.setter
    def rotation(self, value: int | float) -> None:
        angle = self._finite(value, "rotation")
        self._rotation = angle
        self.game_object.transform.world_rotation = angle

    @property
    def velocity(self) -> Vector2:
        if self._body is not None and self._world is not None:
            return self._world.units.to_engine_vector(self._body.velocity)
        return self._velocity

    @velocity.setter
    def velocity(self, value: VectorLike) -> None:
        self._velocity = Vector2.coerce(value, "velocity")
        if self._body is not None and self._world is not None:
            self._body.velocity = self._world.units.to_physics_vector(self._velocity)
            self._body.activate()

    @property
    def angular_velocity(self) -> float:
        if self._body is not None and self._world is not None:
            return self._world.units.to_engine_angle(self._body.angular_velocity)
        return self._angular_velocity

    @angular_velocity.setter
    def angular_velocity(self, value: int | float) -> None:
        self._angular_velocity = self._finite(value, "angular_velocity")
        if self._body is not None and self._world is not None:
            self._body.angular_velocity = self._world.units.to_physics_angle(self._angular_velocity)
            self._body.activate()

    @property
    def world(self) -> PhysicsWorld:
        if self._world is None:
            raise EngineError("RigidBody2D is not registered in a loaded scene")
        return self._world

    def on_start(self) -> None:
        scene = self.game_object.scene
        if scene is None:
            return
        scene.physics_world._register_body(self)

    def on_destroy(self) -> None:
        if self._world is not None:
            self._world._unregister_body(self)

    def apply_force(self, force: VectorLike, point: VectorLike | None = None) -> None:
        self._ensure_dynamic()
        vector = Vector2.coerce(force, "force")
        if self._body is None or self._world is None:
            raise EngineError("RigidBody2D must be registered before applying forces")
        location = self.position if point is None else Vector2.coerce(point, "point")
        self._body.apply_force_at_world_point(
            self._world.units.to_physics_vector(vector),
            self._world.units.to_physics_position(location),
        )
        self._body.activate()

    def apply_impulse(self, impulse: VectorLike, point: VectorLike | None = None) -> None:
        self._ensure_dynamic()
        vector = Vector2.coerce(impulse, "impulse")
        if self._body is None or self._world is None:
            raise EngineError("RigidBody2D must be registered before applying impulses")
        location = self.position if point is None else Vector2.coerce(point, "point")
        self._body.apply_impulse_at_world_point(
            self._world.units.to_physics_vector(vector),
            self._world.units.to_physics_position(location),
        )
        self._body.activate()

    def apply_torque(self, torque: int | float) -> None:
        self._ensure_dynamic()
        amount = self._finite(torque, "torque")
        if self._body is None or self._world is None:
            raise EngineError("RigidBody2D must be registered before applying torque")
        scale = self._world.units.pixels_per_unit
        self._body.torque -= amount / (scale * scale)
        self._body.activate()

    def apply_angular_impulse(self, impulse: int | float) -> None:
        self._ensure_dynamic()
        amount = self._finite(impulse, "angular_impulse")
        if self._body is None or self._world is None:
            raise EngineError("RigidBody2D must be registered before applying angular impulses")
        scale = self._world.units.pixels_per_unit
        self._body.angular_velocity -= amount / (scale * scale * self._body.moment)
        self._body.activate()

    def move_position(self, value: VectorLike) -> None:
        self.position = value

    def move_rotation(self, value: int | float) -> None:
        self.rotation = value

    def sleep(self) -> None:
        if self._body is None:
            return
        try:
            self._body.sleep()
        except AssertionError as exc:
            raise EngineError("Sleeping is unavailable until the world configures sleep thresholds") from exc

    def wake(self) -> None:
        if self._body is not None:
            self._body.activate()

    def _ensure_dynamic(self) -> None:
        if self.body_type is not BodyType.DYNAMIC:
            raise EngineError("Forces and impulses can only be applied to dynamic bodies")

    def _refresh_shapes(self) -> None:
        if self._world is not None:
            self._world._refresh_body_shapes(self)

    @property
    def sleeping(self) -> bool:
        return bool(self._body is not None and self._body.is_sleeping)

    def _transform_changed(self, field: str) -> None:
        if self._syncing_transform or self._body is None or self._world is None:
            return
        transform = self.game_object.transform
        self._world._teleport(
            self,
            position=transform.world_position if field == "position" else None,
            rotation=transform.world_rotation if field == "rotation" else None,
        )

    def _sync_from_backend(self) -> None:
        if self._body is None or self._world is None:
            return
        self._position = self._world.units.to_engine_position(self._body.position)
        self._rotation = self._world.units.to_engine_angle(self._body.angle)
        self._velocity = self._world.units.to_engine_vector(self._body.velocity)
        self._angular_velocity = self._world.units.to_engine_angle(self._body.angular_velocity)
        self._syncing_transform = True
        try:
            self.game_object.transform.world_position = self._position
            self.game_object.transform.world_rotation = self._rotation
        finally:
            self._syncing_transform = False

    def _save_previous_state(self) -> None:
        self._previous_position = self.position
        self._previous_rotation = self.rotation

    @contextmanager
    def _render_interpolated(self, alpha: float) -> Iterator[None]:
        if self._body is None or self._world is None or self.body_type is BodyType.STATIC:
            yield
            return
        transform = self.game_object.transform
        saved_position, saved_rotation = transform.position, transform.rotation
        position = self._previous_position + (self.position - self._previous_position) * alpha
        rotation = self._previous_rotation + (self.rotation - self._previous_rotation) * alpha
        self._syncing_transform = True
        try:
            transform.world_position = position
            transform.world_rotation = rotation
            yield
        finally:
            transform.position = saved_position
            transform.rotation = saved_rotation
            self._syncing_transform = False

    @staticmethod
    def _finite(value: int | float, name: str) -> float:
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    @classmethod
    def _positive(cls, value: int | float, name: str) -> float:
        result = cls._finite(value, name)
        if result <= 0:
            raise ValueError(f"{name} must be positive")
        return result

    @classmethod
    def _non_negative(cls, value: int | float, name: str) -> float:
        result = cls._finite(value, name)
        if result < 0:
            raise ValueError(f"{name} must be non-negative")
        return result
