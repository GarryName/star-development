from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
import time
from typing import Callable, TYPE_CHECKING

from star_engine.errors import EngineError
from star_engine.physics.events import CollisionEvent, CollisionPhase, PhysicsHit
from star_engine.physics.units import PhysicsUnits
from star_engine.scene.transform import Vector2, VectorLike

if TYPE_CHECKING:
    import pymunk
    from star_engine.graphics.renderer import Renderer
    from star_engine.physics.colliders import Collider2D, CollisionFilter
    from star_engine.physics.rigid_body import RigidBody2D
    from star_engine.scene.scene import Scene


@dataclass(frozen=True, slots=True)
class PhysicsDiagnostics:
    active_bodies: int
    sleeping_bodies: int
    substeps: int
    update_seconds: float
    gravity: Vector2
    accumulator: float
    dropped_time: float


class PhysicsWorld:
    """Fixed-step physics world owned by exactly one scene."""

    def __init__(
        self,
        scene: Scene,
        *,
        gravity: VectorLike = (0, 980),
        pixels_per_unit: int | float = 100,
        frequency: int | float = 60,
        max_substeps: int = 8,
        max_frame_time: int | float = 0.25,
        iterations: int = 10,
        enabled: bool = True,
        bounds: tuple[int | float, int | float, int | float, int | float] | None = None,
    ) -> None:
        if scene is None:
            raise TypeError("scene is required")
        try:
            import pymunk
        except ImportError as exc:
            raise EngineError(
                'Pymunk is required for physics; install STAR Engine with "python -m pip install -e .[engine]"'
            ) from exc
        self._pymunk = pymunk
        self._scene = scene
        self.units = PhysicsUnits(pixels_per_unit)
        self._frequency = self._positive(frequency, "frequency")
        self._max_substeps = self._positive_int(max_substeps, "max_substeps")
        self._max_frame_time = self._positive(max_frame_time, "max_frame_time")
        self._iterations = self._positive_int(iterations, "iterations")
        if type(enabled) is not bool:
            raise TypeError("enabled must be a boolean")
        self._enabled = enabled
        self._gravity = Vector2.coerce(gravity, "gravity")
        self._bounds = self._validate_bounds(bounds)
        self._space = pymunk.Space()
        self._space.gravity = self.units.to_physics_vector(self._gravity)
        self._space.iterations = self._iterations
        self._space.sleep_time_threshold = 0.5
        self._space.on_collision(
            None,
            None,
            begin=self._on_collision_begin,
            pre_solve=self._on_collision_pre_solve,
            post_solve=self._on_collision_post_solve,
            separate=self._on_collision_separate,
        )
        self._bodies: dict[str, RigidBody2D] = {}
        self._shape_colliders: dict[object, Collider2D] = {}
        self._accumulator = 0.0
        self._dropped_time = 0.0
        self._last_substeps = 0
        self._update_seconds = 0.0
        self._step_index = 0
        self._active = scene.loaded
        self._disposed = False
        self._event_subscribers: dict[CollisionPhase, dict[int, Callable[[CollisionEvent], None]]] = defaultdict(dict)
        self._fixed_update_subscribers: dict[int, Callable[[float], None]] = {}
        self._next_subscription = 1
        self._pending_events: list[CollisionEvent] = []
        self._safe_queue: list[Callable[[], None]] = []
        self._active_pairs: set[tuple[str, str]] = set()
        self._pair_started_step: dict[tuple[str, str], int] = {}
        self._last_contacts: list[CollisionEvent] = []

    @property
    def gravity(self) -> Vector2:
        return self._gravity

    @gravity.setter
    def gravity(self, value: VectorLike) -> None:
        self._gravity = Vector2.coerce(value, "gravity")
        self._space.gravity = self.units.to_physics_vector(self._gravity)

    @property
    def bounds(self) -> tuple[float, float, float, float] | None:
        return self._bounds

    @bounds.setter
    def bounds(self, value: tuple[int | float, int | float, int | float, int | float] | None) -> None:
        self._bounds = self._validate_bounds(value)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        if type(value) is not bool:
            raise TypeError("enabled must be a boolean")
        self._enabled = value
        if not value:
            self._accumulator = 0.0

    @property
    def frequency(self) -> float:
        return self._frequency

    @frequency.setter
    def frequency(self, value: int | float) -> None:
        self._frequency = self._positive(value, "frequency")
        self._accumulator = min(self._accumulator, self.fixed_step)

    @property
    def fixed_step(self) -> float:
        return 1.0 / self._frequency

    @property
    def max_substeps(self) -> int:
        return self._max_substeps

    @max_substeps.setter
    def max_substeps(self, value: int) -> None:
        self._max_substeps = self._positive_int(value, "max_substeps")

    @property
    def max_frame_time(self) -> float:
        return self._max_frame_time

    @max_frame_time.setter
    def max_frame_time(self, value: int | float) -> None:
        self._max_frame_time = self._positive(value, "max_frame_time")

    @property
    def accumulator(self) -> float:
        return self._accumulator

    @property
    def interpolation_alpha(self) -> float:
        return min(1.0, self._accumulator / self.fixed_step)

    @property
    def body_count(self) -> int:
        return sum(
            body._body is not None and body._body in self._space.bodies
            for body in self._bodies.values()
        )

    @property
    def diagnostics(self) -> PhysicsDiagnostics:
        sleeping = sum(
            body._body is not None
            and body._body in self._space.bodies
            and body.body_type.value == "dynamic"
            and body._body.is_sleeping
            for body in self._bodies.values()
        )
        return PhysicsDiagnostics(
            self.body_count,
            sleeping,
            self._last_substeps,
            self._update_seconds,
            self._gravity,
            self._accumulator,
            self._dropped_time,
        )

    def subscribe(
        self,
        phase: CollisionPhase | str,
        callback: Callable[[CollisionEvent], None],
    ) -> int:
        self._ensure_alive()
        selected = self._phase(phase)
        if not callable(callback):
            raise TypeError("callback must be callable")
        token = self._next_subscription
        self._next_subscription += 1
        self._event_subscribers[selected][token] = callback
        return token

    def subscribe_fixed_update(self, callback: Callable[[float], None]) -> int:
        self._ensure_alive()
        if not callable(callback):
            raise TypeError("callback must be callable")
        token = self._next_subscription
        self._next_subscription += 1
        self._fixed_update_subscribers[token] = callback
        return token

    def unsubscribe(self, token: int) -> bool:
        if type(token) is not int:
            raise TypeError("subscription token must be an integer")
        if self._fixed_update_subscribers.pop(token, None) is not None:
            return True
        for subscribers in self._event_subscribers.values():
            if subscribers.pop(token, None) is not None:
                return True
        return False

    def defer(self, callback: Callable[[], None]) -> None:
        """Queue world mutations and scene transitions until after the current step."""
        self._ensure_alive()
        if not callable(callback):
            raise TypeError("callback must be callable")
        self._safe_queue.append(callback)

    def update(self, delta_time: int | float) -> None:
        self._ensure_alive()
        elapsed = self._finite(delta_time, "delta_time")
        if elapsed < 0:
            raise ValueError("delta_time must be non-negative")
        self._last_substeps = 0
        if not self._active or not self._enabled:
            return
        started = time.perf_counter()
        self._sync_activation()
        self._sync_external_transforms()
        accepted = min(elapsed, self._max_frame_time)
        self._dropped_time += elapsed - accepted
        self._accumulator += accepted
        step = self.fixed_step
        while self._accumulator + 1e-12 >= step and self._last_substeps < self._max_substeps:
            for body in self._bodies.values():
                if body._body is not None and body._body in self._space.bodies:
                    body._save_previous_state()
            self._last_contacts.clear()
            self._space.step(step)
            self._step_index += 1
            self._last_substeps += 1
            self._accumulator -= step
            for body in self._bodies.values():
                if body._body is not None and body._body in self._space.bodies:
                    body._sync_from_backend()
            self._dispatch_pending_events()
            self._dispatch_fixed_update(step)
            self._run_safe_queue()
            if not self._active or self._disposed:
                break
        if self._accumulator >= step:
            retained = math.fmod(self._accumulator, step)
            self._dropped_time += self._accumulator - retained
            self._accumulator = retained
        self._update_seconds = time.perf_counter() - started

    def cleanup(self) -> None:
        if self._disposed:
            return
        self._active = False
        for body in tuple(self._bodies.values()):
            self._unregister_body(body)
        self._event_subscribers.clear()
        self._fixed_update_subscribers.clear()
        self._pending_events.clear()
        self._safe_queue.clear()
        self._active_pairs.clear()
        self._pair_started_step.clear()
        self._last_contacts.clear()
        self._disposed = True

    def query_point(
        self,
        point: VectorLike,
        *,
        max_distance: int | float = 0,
        collision_filter: CollisionFilter | None = None,
    ) -> tuple[PhysicsHit, ...]:
        distance = self._non_negative(max_distance, "max_distance")
        position = self.units.to_physics_position(Vector2.coerce(point, "point"))
        results = self._space.point_query(
            position,
            self.units.to_physics_length(distance),
            self._query_filter(collision_filter),
        )
        hits = []
        for result in results:
            hit = self._hit(result.shape, result.point, result.gradient, result.distance)
            if hit is not None:
                hits.append(hit)
        return tuple(sorted(hits, key=lambda hit: hit.distance))

    def raycast(
        self,
        start: VectorLike,
        end: VectorLike,
        *,
        collision_filter: CollisionFilter | None = None,
    ) -> tuple[PhysicsHit, ...]:
        first = self.units.to_physics_position(Vector2.coerce(start, "start"))
        last = self.units.to_physics_position(Vector2.coerce(end, "end"))
        delta = Vector2.coerce(end, "end") - Vector2.coerce(start, "start")
        length = delta.x * delta.x + delta.y * delta.y
        if length == 0:
            raise ValueError("raycast start and end must differ")
        results = self._space.segment_query(
            first,
            last,
            0,
            self._query_filter(collision_filter),
        )
        hits = []
        for result in results:
            hit = self._hit(
                result.shape,
                result.point,
                result.normal,
                result.alpha * math.sqrt(length),
                result.alpha,
            )
            if hit is not None:
                hits.append(hit)
        return tuple(sorted(hits, key=lambda hit: hit.fraction))

    def query_aabb(
        self,
        bounds: tuple[int | float, int | float, int | float, int | float],
        *,
        collision_filter: CollisionFilter | None = None,
    ) -> tuple[PhysicsHit, ...]:
        if not isinstance(bounds, tuple) or len(bounds) != 4:
            raise TypeError("bounds must be an (x, y, width, height) tuple")
        x, y, width, height = (self._finite(value, "bounds") for value in bounds)
        if width <= 0 or height <= 0:
            raise ValueError("AABB width and height must be positive")
        left, right = sorted((x, x + width))
        top, bottom = sorted((y, y + height))
        scale = self.units.pixels_per_unit
        box = self._pymunk.BB(left / scale, -bottom / scale, right / scale, -top / scale)
        shapes = self._space.bb_query(box, self._query_filter(collision_filter))
        return tuple(
            hit
            for shape in shapes
            if (hit := self._hit(shape, shape.body.position, self._pymunk.Vec2d(0, 0))) is not None
        )

    def overlap_circle(
        self,
        center: VectorLike,
        radius: int | float,
        *,
        collision_filter: CollisionFilter | None = None,
    ) -> tuple[PhysicsHit, ...]:
        size = self._positive(radius, "radius")
        body = self._pymunk.Body(body_type=self._pymunk.Body.STATIC)
        body.position = self.units.to_physics_position(Vector2.coerce(center, "center"))
        query = self._pymunk.Circle(body, self.units.to_physics_length(size))
        query.filter = self._query_filter(collision_filter)
        infos = self._space.shape_query(query)
        return tuple(
            hit
            for info in infos
            if (
                hit := self._hit(
                    info.shape,
                    info.contact_point_set.points[0].point_a,
                    info.contact_point_set.normal,
                )
            ) is not None
        )

    def overlap_box(
        self,
        center: VectorLike,
        size: VectorLike,
        *,
        rotation: int | float = 0,
        collision_filter: CollisionFilter | None = None,
    ) -> tuple[PhysicsHit, ...]:
        dimensions = Vector2.coerce(size, "size")
        if dimensions.x <= 0 or dimensions.y <= 0:
            raise ValueError("Box dimensions must be positive")
        angle = self.units.to_physics_angle(rotation)
        body = self._pymunk.Body(body_type=self._pymunk.Body.STATIC)
        body.position = self.units.to_physics_position(Vector2.coerce(center, "center"))
        body.angle = angle
        box = dimensions / self.units.pixels_per_unit
        query = self._pymunk.Poly.create_box(body, (box.x, box.y))
        query.filter = self._query_filter(collision_filter)
        infos = self._space.shape_query(query)
        return tuple(
            hit
            for info in infos
            if (
                hit := self._hit(
                    info.shape,
                    info.contact_point_set.points[0].point_a,
                    info.contact_point_set.normal,
                )
            ) is not None
        )

    def debug_render(self, renderer: Renderer, *, enabled: bool = True) -> None:
        from star_engine.physics.debug import PhysicsDebugRenderer

        PhysicsDebugRenderer(self, enabled=enabled).render(renderer)

    def _activate(self) -> None:
        self._ensure_alive()
        self._active = True
        for game_object in self._scene.objects:
            from star_engine.physics.rigid_body import RigidBody2D

            body = game_object.get_component(RigidBody2D)
            if body is not None:
                self._register_body(body)

    def _deactivate(self) -> None:
        if self._disposed:
            return
        self._active = False
        for body in tuple(self._bodies.values()):
            self._unregister_body(body)
        self._pending_events.clear()
        self._safe_queue.clear()
        self._active_pairs.clear()
        self._pair_started_step.clear()

    def _register_body(self, rigid_body: RigidBody2D) -> None:
        self._ensure_alive()
        game_object = rigid_body.game_object
        if game_object.scene is not self._scene:
            raise EngineError("Rigid body belongs to a different scene")
        existing = self._bodies.get(game_object.id)
        if existing is not None:
            if existing is rigid_body:
                return
            raise EngineError("A game object cannot have multiple RigidBody2D components")
        self._bodies[game_object.id] = rigid_body
        rigid_body._world = self
        if self._active:
            try:
                self._build_backend_body(rigid_body)
            except Exception:
                self._unregister_body(rigid_body)
                raise

    def _unregister_body(self, rigid_body: RigidBody2D) -> None:
        game_object = rigid_body._game_object
        body = rigid_body._body
        if body is not None:
            rigid_body._sync_from_backend()
            for shape in tuple(rigid_body._shapes):
                collider = self._shape_colliders.pop(shape, None)
                if shape in self._space.shapes:
                    self._space.remove(shape)
                if collider is not None:
                    collider._shape = None
                shape.user_data = None
            if body in self._space.bodies:
                self._space.remove(body)
        if game_object is not None:
            from star_engine.physics.colliders import Collider2D

            for collider in game_object.get_components(Collider2D):
                collider._shape = None
        self._bodies.pop(game_object.id if game_object else "", None)
        rigid_body._body = None
        rigid_body._shapes.clear()
        rigid_body._world = None

    def _set_body_active(self, rigid_body: RigidBody2D, active: bool) -> None:
        if rigid_body._body is None:
            return
        should_be_in_space = active and rigid_body.game_object.active_in_hierarchy
        is_in_space = rigid_body._body in self._space.bodies
        if should_be_in_space and not is_in_space:
            self._space.add(rigid_body._body, *rigid_body._shapes)
            rigid_body._body.activate()
        elif not should_be_in_space and is_in_space:
            for shape in tuple(rigid_body._shapes):
                if shape in self._space.shapes:
                    self._space.remove(shape)
            self._space.remove(rigid_body._body)

    def _build_backend_body(self, rigid_body: RigidBody2D) -> None:
        from star_engine.physics.colliders import Collider2D
        from star_engine.physics.rigid_body import BodyType

        body_type = {
            BodyType.STATIC: self._pymunk.Body.STATIC,
            BodyType.DYNAMIC: self._pymunk.Body.DYNAMIC,
            BodyType.KINEMATIC: self._pymunk.Body.KINEMATIC,
        }[rigid_body.body_type]
        if rigid_body.body_type is BodyType.DYNAMIC:
            body = self._pymunk.Body(
                rigid_body.mass,
                rigid_body._moment or 1.0,
                body_type=body_type,
            )
        else:
            body = self._pymunk.Body(body_type=body_type)
        body.position = self.units.to_physics_position(rigid_body.game_object.transform.world_position)
        body.angle = self.units.to_physics_angle(rigid_body.game_object.transform.world_rotation)
        body.velocity = self.units.to_physics_vector(rigid_body._velocity)
        body.angular_velocity = self.units.to_physics_angle(rigid_body._angular_velocity)
        body.velocity_func = lambda selected, gravity, damping, dt: self._pymunk.Body.update_velocity(
            selected,
            gravity * rigid_body.gravity_scale,
            damping,
            dt,
        )
        rigid_body._body = body
        rigid_body._shapes = []
        colliders = rigid_body.game_object.get_components(Collider2D)
        moment = 0.0
        try:
            for collider in colliders:
                shape = collider._make_shape(body, self)
                collider._shape = shape
                rigid_body._shapes.append(shape)
                self._shape_colliders[shape] = collider
                if rigid_body.body_type is BodyType.DYNAMIC and rigid_body._moment is None:
                    moment += self._shape_moment(collider, shape, rigid_body.mass / max(1, len(colliders)))
        except Exception:
            for shape in tuple(rigid_body._shapes):
                collider = self._shape_colliders.pop(shape, None)
                if collider is not None:
                    collider._shape = None
                shape.user_data = None
            rigid_body._shapes.clear()
            rigid_body._body = None
            raise
        if rigid_body.body_type is BodyType.DYNAMIC:
            body.moment = rigid_body._moment or max(moment, 1e-6)
        if rigid_body.active and rigid_body.game_object.active_in_hierarchy:
            self._space.add(body, *rigid_body._shapes)
        rigid_body._sync_from_backend()
        rigid_body._save_previous_state()

    def _shape_moment(self, collider, shape, mass: float) -> float:
        if isinstance(shape, self._pymunk.Circle):
            return self._pymunk.moment_for_circle(mass, 0, shape.radius, shape.offset)
        if isinstance(shape, self._pymunk.Segment):
            return self._pymunk.moment_for_segment(mass, shape.a, shape.b, shape.radius)
        return self._pymunk.moment_for_poly(mass, shape.get_vertices())

    def _refresh_body_shapes(self, rigid_body: RigidBody2D) -> None:
        if rigid_body._world is not self or rigid_body._body is None:
            return
        was_active = rigid_body._body in self._space.bodies
        body = rigid_body._body
        for shape in tuple(rigid_body._shapes):
            if shape in self._space.shapes:
                self._space.remove(shape)
            self._shape_colliders.pop(shape, None)
            if shape.user_data is not None:
                shape.user_data._shape = None
        rigid_body._shapes.clear()
        from star_engine.physics.colliders import Collider2D

        colliders = rigid_body.game_object.get_components(Collider2D)
        moment = 0.0
        try:
            for collider in colliders:
                shape = collider._make_shape(body, self)
                collider._shape = shape
                rigid_body._shapes.append(shape)
                self._shape_colliders[shape] = collider
                if rigid_body.body_type.value == "dynamic" and rigid_body._moment is None:
                    moment += self._shape_moment(collider, shape, rigid_body.mass / max(1, len(colliders)))
        except Exception:
            for shape in tuple(rigid_body._shapes):
                collider = self._shape_colliders.pop(shape, None)
                if collider is not None:
                    collider._shape = None
                shape.user_data = None
            rigid_body._shapes.clear()
            raise
        if rigid_body.body_type.value == "dynamic":
            body.moment = rigid_body._moment or max(moment, 1e-6)
        if was_active:
            self._space.add(*rigid_body._shapes)
            body.activate()

    def _recalculate_moment(self, rigid_body: RigidBody2D) -> None:
        if rigid_body._body is None or rigid_body._moment is not None:
            return
        if not rigid_body._shapes:
            rigid_body._body.moment = max(rigid_body.mass * 1e-4, 1e-6)
            return
        moment = sum(
            self._shape_moment(
                self._shape_colliders[shape],
                shape,
                rigid_body.mass / len(rigid_body._shapes),
            )
            for shape in rigid_body._shapes
        )
        rigid_body._body.moment = max(moment, 1e-6)

    def _teleport(
        self,
        rigid_body: RigidBody2D,
        *,
        position: Vector2 | None = None,
        rotation: float | None = None,
    ) -> None:
        body = rigid_body._body
        if body is None:
            return
        if position is not None:
            body.position = self.units.to_physics_position(position)
            rigid_body._position = position
            rigid_body._previous_position = position
        if rotation is not None:
            body.angle = self.units.to_physics_angle(rotation)
            rigid_body._rotation = rotation
            rigid_body._previous_rotation = rotation
        body.activate()
        self._space.reindex_shapes_for_body(body)

    def _sync_activation(self) -> None:
        for rigid_body in tuple(self._bodies.values()):
            desired = rigid_body.active and rigid_body.game_object.active_in_hierarchy
            present = rigid_body._body is not None and rigid_body._body in self._space.bodies
            if desired != present:
                self._set_body_active(rigid_body, rigid_body.active)

    def _sync_external_transforms(self) -> None:
        for rigid_body in tuple(self._bodies.values()):
            if (
                rigid_body._body is None
                or rigid_body._body not in self._space.bodies
                or not rigid_body.game_object.active_in_hierarchy
            ):
                continue
            transform = rigid_body.game_object.transform
            position, rotation = transform.world_position, transform.world_rotation
            if (
                abs(position.x - rigid_body.position.x) > 1e-6
                or abs(position.y - rigid_body.position.y) > 1e-6
                or abs(rotation - rigid_body.rotation) > 1e-6
            ):
                self._teleport(
                    rigid_body,
                    position=position,
                    rotation=rotation,
                )

    def _make_event(self, arbiter, phase: CollisionPhase) -> CollisionEvent | None:
        shape_a, shape_b = arbiter.shapes
        collider_a = self._shape_colliders.get(shape_a)
        collider_b = self._shape_colliders.get(shape_b)
        if collider_a is None or collider_b is None:
            return None
        object_a, object_b = collider_a._game_object, collider_b._game_object
        if (
            object_a is None
            or object_b is None
            or object_a.destroyed
            or object_b.destroyed
            or object_a.scene is not self._scene
            or object_b.scene is not self._scene
        ):
            return None
        is_sensor = collider_a.sensor or collider_b.sensor
        if is_sensor:
            phase = {
                CollisionPhase.BEGIN: CollisionPhase.TRIGGER_ENTER,
                CollisionPhase.STAY: CollisionPhase.TRIGGER_STAY,
                CollisionPhase.SEPARATE: CollisionPhase.TRIGGER_EXIT,
            }[phase]
        points = ()
        normal = Vector2(0, 0)
        if phase not in (CollisionPhase.SEPARATE, CollisionPhase.TRIGGER_EXIT):
            contact_set = arbiter.contact_point_set
            normal = Vector2(contact_set.normal.x, -contact_set.normal.y)
            points = tuple(
                self.units.to_engine_position((point.point_a.x, point.point_a.y))
                for point in contact_set.points
            )
        impulse = Vector2()
        if phase in (CollisionPhase.STAY, CollisionPhase.TRIGGER_STAY):
            try:
                vector = arbiter.total_impulse
                impulse = self.units.to_engine_vector((vector.x, vector.y))
            except (AssertionError, AttributeError):
                pass
        event = CollisionEvent(
            phase,
            object_a.id,
            object_b.id,
            collider_a.id,
            collider_b.id,
            normal,
            points,
            impulse,
            is_sensor,
        )
        if points:
            self._last_contacts.append(event)
        return event

    def _on_collision_begin(self, arbiter, space, data) -> bool:
        pair = self._pair_key(arbiter)
        self._active_pairs.add(pair)
        self._pair_started_step[pair] = self._step_index
        event = self._make_event(arbiter, CollisionPhase.BEGIN)
        if event is not None:
            self._pending_events.append(event)
        return True

    def _on_collision_pre_solve(self, arbiter, space, data) -> bool:
        pair = self._pair_key(arbiter)
        if (
            pair in self._active_pairs
            and self._pair_started_step.get(pair) != self._step_index
            and (arbiter.shapes[0].sensor or arbiter.shapes[1].sensor)
        ):
            event = self._make_event(arbiter, CollisionPhase.STAY)
            if event is not None:
                self._pending_events.append(event)
        return True

    def _on_collision_post_solve(self, arbiter, space, data) -> None:
        pair = self._pair_key(arbiter)
        if pair in self._active_pairs and self._pair_started_step.get(pair) != self._step_index:
            event = self._make_event(arbiter, CollisionPhase.STAY)
            if event is not None:
                self._pending_events.append(event)

    def _on_collision_separate(self, arbiter, space, data) -> None:
        pair = self._pair_key(arbiter)
        self._active_pairs.discard(pair)
        self._pair_started_step.pop(pair, None)
        event = self._make_event(arbiter, CollisionPhase.SEPARATE)
        if event is not None:
            self._pending_events.append(event)

    def _dispatch_pending_events(self) -> None:
        events, self._pending_events = self._pending_events, []
        for event in events:
            if not self._active or self._disposed:
                break
            self._dispatch_to_components(event)
            for callback in tuple(self._event_subscribers[event.phase].values()):
                if not self._active or self._disposed:
                    break
                callback(event)

    def _dispatch_to_components(self, event: CollisionEvent) -> None:
        from star_engine.physics.rigid_body import RigidBody2D

        callback_names = {
            CollisionPhase.BEGIN: "on_collision_enter",
            CollisionPhase.STAY: "on_collision_stay",
            CollisionPhase.SEPARATE: "on_collision_exit",
            CollisionPhase.TRIGGER_ENTER: "on_trigger_enter",
            CollisionPhase.TRIGGER_STAY: "on_trigger_stay",
            CollisionPhase.TRIGGER_EXIT: "on_trigger_exit",
        }
        name = callback_names[event.phase]
        for identifier in (event.object_a_id, event.object_b_id):
            game_object = self._scene.get_object(identifier)
            if (
                game_object is None
                or game_object.destroyed
                or game_object.scene is not self._scene
                or not self._scene.loaded
            ):
                continue
            for component in game_object.components:
                if game_object.destroyed:
                    break
                if component._destroyed or component not in game_object.components:
                    continue
                callback = getattr(component, name, None)
                if callable(callback):
                    callback(event)

    def _run_safe_queue(self) -> None:
        callbacks, self._safe_queue = self._safe_queue, []
        for callback in callbacks:
            callback()

    def _dispatch_fixed_update(self, delta_time: float) -> None:
        for callback in tuple(self._fixed_update_subscribers.values()):
            if not self._active or self._disposed:
                break
            callback(delta_time)

    def _hit(self, shape, point, normal, distance=0.0, fraction=0.0) -> PhysicsHit | None:
        collider = self._shape_colliders.get(shape)
        if collider is None or collider._game_object is None:
            return None
        return PhysicsHit(
            collider.game_object.id,
            collider.id,
            self.units.to_engine_position((point.x, point.y)),
            Vector2(normal.x, -normal.y),
            self.units.to_engine_length(distance),
            float(fraction),
        )

    def _query_filter(self, value: CollisionFilter | None):
        from star_engine.physics.colliders import CollisionFilter

        if value is not None and not isinstance(value, CollisionFilter):
            raise TypeError("collision_filter must be a CollisionFilter or None")
        selected = value or CollisionFilter(0xFFFFFFFF, 0xFFFFFFFF)
        return self._pymunk.ShapeFilter(
            group=selected.group,
            categories=selected.categories,
            mask=selected.mask,
        )

    def _pair_key(self, arbiter) -> tuple[str, str]:
        first = self._shape_colliders.get(arbiter.shapes[0])
        second = self._shape_colliders.get(arbiter.shapes[1])
        if first is None or second is None:
            return "", ""
        return tuple(sorted((first.id, second.id)))

    def _ensure_alive(self) -> None:
        if self._disposed:
            raise EngineError("PhysicsWorld has been cleaned up")

    @classmethod
    def _validate_bounds(cls, value):
        if value is None:
            return None
        if not isinstance(value, tuple) or len(value) != 4:
            raise TypeError("bounds must be an (x, y, width, height) tuple or None")
        x, y, width, height = (cls._finite(item, "bounds") for item in value)
        if width <= 0 or height <= 0:
            raise ValueError("Physics bounds dimensions must be positive")
        return x, y, width, height

    @staticmethod
    def _phase(value: CollisionPhase | str) -> CollisionPhase:
        try:
            return value if isinstance(value, CollisionPhase) else CollisionPhase(value)
        except (ValueError, TypeError) as exc:
            raise ValueError("Unknown collision phase") from exc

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

    @staticmethod
    def _positive_int(value: int, name: str) -> int:
        if type(value) is not int or value < 1:
            raise ValueError(f"{name} must be a positive integer")
        return value

    @classmethod
    def _non_negative(cls, value: int | float, name: str) -> float:
        result = cls._finite(value, name)
        if result < 0:
            raise ValueError(f"{name} must be non-negative")
        return result
