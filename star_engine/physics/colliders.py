from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

from star_engine.errors import EngineError
from star_engine.scene.component import Component
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    import pymunk
    from star_engine.physics.world import PhysicsWorld


@dataclass(frozen=True, slots=True)
class CollisionFilter:
    """Bitmask categories and a signed group used to filter collisions."""

    categories: int = 0x0001
    mask: int = 0xFFFFFFFF
    group: int = 0

    def __post_init__(self) -> None:
        if type(self.categories) is not int or not 0 <= self.categories <= 0xFFFFFFFF:
            raise ValueError("categories must be an unsigned 32-bit integer")
        if type(self.mask) is not int or not 0 <= self.mask <= 0xFFFFFFFF:
            raise ValueError("mask must be an unsigned 32-bit integer")
        if type(self.group) is not int or not -(1 << 31) <= self.group < (1 << 31):
            raise ValueError("group must be a signed 32-bit integer")


class Collider2D(Component):
    """Base collider. Dimensions are specified in STAR engine pixels."""

    allow_multiple = True

    def __init__(
        self,
        *,
        offset: VectorLike = (0, 0),
        rotation: int | float = 0,
        friction: int | float = 0.7,
        restitution: int | float = 0,
        sensor: bool = False,
        collision_filter: CollisionFilter | None = None,
    ) -> None:
        super().__init__()
        self._id = str(uuid4())
        self._shape: pymunk.Shape | None = None
        self.offset = Vector2.coerce(offset, "offset")
        self.rotation = self._non_negative_or_signed(rotation, "rotation")
        self._friction = self._non_negative(friction, "friction")
        self._restitution = self._bounded(restitution, "restitution", 0, 1)
        if type(sensor) is not bool:
            raise TypeError("sensor must be a boolean")
        if collision_filter is not None and not isinstance(collision_filter, CollisionFilter):
            raise TypeError("collision_filter must be a CollisionFilter or None")
        self._sensor = sensor
        self._collision_filter = collision_filter or CollisionFilter()

    @property
    def id(self) -> str:
        return self._id

    @property
    def collision_filter(self) -> CollisionFilter:
        return self._collision_filter

    @collision_filter.setter
    def collision_filter(self, value: CollisionFilter) -> None:
        if not isinstance(value, CollisionFilter):
            raise TypeError("collision_filter must be a CollisionFilter")
        self._collision_filter = value
        if self._shape is not None:
            self._shape.filter = self._pymunk_filter()

    @property
    def friction(self) -> float:
        return self._friction

    @friction.setter
    def friction(self, value: int | float) -> None:
        self._friction = self._non_negative(value, "friction")
        if self._shape is not None:
            self._shape.friction = self._friction

    @property
    def restitution(self) -> float:
        return self._restitution

    @restitution.setter
    def restitution(self, value: int | float) -> None:
        self._restitution = self._bounded(value, "restitution", 0, 1)
        if self._shape is not None:
            self._shape.elasticity = self._restitution

    @property
    def sensor(self) -> bool:
        return self._sensor

    @sensor.setter
    def sensor(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("sensor must be a boolean")
        self._sensor = value
        if self._shape is not None:
            self._shape.sensor = value

    def on_start(self) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        body = self.game_object.get_component(RigidBody2D)
        if body is None:
            raise EngineError("A collider must be attached to a game object with RigidBody2D")
        body._refresh_shapes()

    def on_destroy(self) -> None:
        game_object = self._game_object
        if game_object is None:
            return
        from star_engine.physics.rigid_body import RigidBody2D

        body = game_object.get_component(RigidBody2D)
        if body is not None and not body._destroyed:
            body._refresh_shapes()

    def _make_shape(self, body, world: PhysicsWorld):
        raise NotImplementedError

    @staticmethod
    def _finite(value: int | float, name: str) -> float:
        import math

        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    @classmethod
    def _non_negative(cls, value: int | float, name: str) -> float:
        result = cls._finite(value, name)
        if result < 0:
            raise ValueError(f"{name} must be non-negative")
        return result

    @classmethod
    def _non_negative_or_signed(cls, value: int | float, name: str) -> float:
        return cls._finite(value, name)

    @classmethod
    def _bounded(cls, value: int | float, name: str, minimum: float, maximum: float) -> float:
        result = cls._finite(value, name)
        if not minimum <= result <= maximum:
            raise ValueError(f"{name} must be between {minimum} and {maximum}")
        return result

    def _configure_shape(self, shape) -> None:
        shape.friction = self.friction
        shape.elasticity = self.restitution
        shape.sensor = self.sensor
        shape.filter = self._pymunk_filter()
        shape.user_data = self

    def _pymunk_filter(self):
        import pymunk

        selected = self.collision_filter
        return pymunk.ShapeFilter(
            group=selected.group,
            categories=selected.categories,
            mask=selected.mask,
        )

    def _local_point(self, value: VectorLike, world: PhysicsWorld) -> tuple[float, float]:
        point = Vector2.coerce(value, "point")
        radians = world.units.to_physics_angle(self.rotation)
        import math

        cosine, sine = math.cos(radians), math.sin(radians)
        rotated = Vector2(point.x * cosine - point.y * sine, point.x * sine + point.y * cosine)
        return world.units.to_physics_position(rotated + self.offset)


class BoxCollider(Collider2D):
    def __init__(self, size: VectorLike = (32, 32), **kwargs) -> None:
        super().__init__(**kwargs)
        self.size = Vector2.coerce(size, "size")
        if self.size.x <= 0 or self.size.y <= 0:
            raise ValueError("Box collider dimensions must be positive")

    def _make_shape(self, body, world):
        import pymunk

        half = self.size * 0.5
        vertices = [
            self._local_point((-half.x, -half.y), world),
            self._local_point((half.x, -half.y), world),
            self._local_point((half.x, half.y), world),
            self._local_point((-half.x, half.y), world),
        ]
        shape = pymunk.Poly(body, vertices)
        self._configure_shape(shape)
        return shape


class CircleCollider(Collider2D):
    def __init__(self, radius: int | float = 16, **kwargs) -> None:
        super().__init__(**kwargs)
        self.radius = self._non_negative(radius, "radius")
        if self.radius <= 0:
            raise ValueError("Circle collider radius must be positive")

    def _make_shape(self, body, world):
        import pymunk

        shape = pymunk.Circle(
            body,
            world.units.to_physics_length(self.radius),
            self._local_point((0, 0), world),
        )
        self._configure_shape(shape)
        return shape


class SegmentCollider(Collider2D):
    def __init__(
        self,
        start: VectorLike,
        end: VectorLike,
        radius: int | float = 0,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.start = Vector2.coerce(start, "start")
        self.end = Vector2.coerce(end, "end")
        self.radius = self._non_negative(radius, "radius")
        if self.start == self.end:
            raise ValueError("Segment collider endpoints must differ")

    def _make_shape(self, body, world):
        import pymunk

        shape = pymunk.Segment(
            body,
            self._local_point(self.start, world),
            self._local_point(self.end, world),
            world.units.to_physics_length(self.radius),
        )
        self._configure_shape(shape)
        return shape


class PolygonCollider(Collider2D):
    def __init__(self, vertices: tuple[VectorLike, ...] | list[VectorLike], **kwargs) -> None:
        super().__init__(**kwargs)
        if not isinstance(vertices, (tuple, list)) or len(vertices) < 3:
            raise ValueError("Polygon collider requires at least three vertices")
        self.vertices = tuple(Vector2.coerce(point, "vertex") for point in vertices)
        if len(set(self.vertices)) < 3:
            raise ValueError("Polygon collider requires at least three distinct vertices")

    def _make_shape(self, body, world):
        import pymunk

        vertices = [self._local_point(point, world) for point in self.vertices]
        try:
            shape = pymunk.Poly(body, vertices)
        except (ValueError, AssertionError) as exc:
            raise ValueError(f"Invalid polygon collider vertices: {exc}") from exc
        self._configure_shape(shape)
        return shape
