# STAR Engine Physics

STAR Engine physics is an optional engine subsystem. Public APIs expose STAR
types, identifiers, vectors, and immutable result records; the Pymunk `Space`,
`Body`, and `Shape` objects remain private implementation details.

## Installation and backend

Install the engine extra to get Pygame CE and the pinned physics backend:

```powershell
python -m pip install -e ".[engine]"
```

The backend is **Pymunk 7.4.0**, licensed under MIT. Its release supports
Python 3.9+ and provides a native `cp314-win_amd64` wheel. On Python 3.14 it
requires `cffi>=2.0.0` (with `pycparser` as a transitive dependency). This
release was installed and exercised on Windows 11 / Python 3.14.7; a
deterministic 60-step simulation completed successfully. The core STAR
Language package still declares no mandatory runtime dependencies; Pymunk is
only installed through the optional `engine` extra.

## Scene worlds and fixed-step simulation

Each scene owns an independent, lazily created `PhysicsWorld`. Configure it
before loading the scene. Loading registers bodies; unloading removes backend
resources while preserving component definitions for a later reload. Removing
a scene disposes its world. A world is advanced automatically by
`Scene.update()` after scene and game-object update callbacks, so components
can apply forces before the next fixed simulation step.

```python
scene.physics_world.gravity = (0, 900)  # pixels / second squared
scene.physics_world.frequency = 60
scene.physics_world.max_substeps = 8
scene.physics_world.max_frame_time = 0.2
```

The accumulator decouples simulation frequency from render FPS. A frame-time
spike is clamped by `max_frame_time`; if `max_substeps` is reached, excess
whole-step time is dropped and counted in diagnostics rather than causing an
unbounded catch-up spiral. Rendered dynamic transforms interpolate between the
last two fixed-step states. Manual transform edits and rigid-body position or
rotation assignments teleport the backend body and reindex its broadphase
shapes. Physics drives dynamic transforms; non-physics objects retain normal
transform behavior.

Worlds use a configurable pixel scale (default 100 pixels per physics unit).
STAR coordinates use pixels, positive Y downward, and positive rotation
clockwise. Pymunk uses physics units, positive Y upward, and positive rotation
counterclockwise. `PhysicsUnits` centrally converts positions, vectors,
lengths, and angles. Gravity, velocity, force, impulse, and collider geometry
follow that conversion. `RigidBody2D` controls its object's world position and
rotation; collider dimensions are pixel values and do not inherit transform
scale.

## Rigid bodies and colliders

```python
from star_engine import (
    BodyType,
    BoxCollider,
    CircleCollider,
    RigidBody2D,
    SegmentCollider,
)

crate = scene.create_object("Crate")
crate.transform.position = (240, 40)
body = crate.add_component(
    RigidBody2D(BodyType.DYNAMIC, mass=2, gravity_scale=1)
)
crate.add_component(BoxCollider((32, 32), friction=0.7, restitution=0.2))

floor = scene.create_object("Floor")
floor.transform.position = (400, 560)
floor.add_component(RigidBody2D(BodyType.STATIC))
floor.add_component(SegmentCollider((-300, 0), (300, 0), radius=4))
```

`BodyType` supports `STATIC`, `DYNAMIC`, and `KINEMATIC`. Mass is positive for
dynamic bodies. Dynamic bodies respond to gravity and collisions; static
bodies do not move; kinematic bodies move from assigned velocity without
responding to forces. `RigidBody2D.active` removes/restores the body and its
colliders from the simulation; disabling the owning GameObject also suspends
its body. `sleep()` and `wake()` control backend sleeping for dynamics.

`BoxCollider(size)`, `CircleCollider(radius)`, `SegmentCollider(start, end,
radius=0)`, and `PolygonCollider(vertices)` support local offsets and clockwise
rotation. Sizes/radii are positive; segment endpoints must differ; polygons
need at least three distinct convex vertices accepted by the backend.
`friction` is non-negative and `restitution` lies between 0 and 1. Sensors
participate in overlap detection but do not resolve collisions.

Forces act over time; impulses change velocity immediately. Positions passed
as an optional application point are world-space pixels:

```python
body.apply_force((0, -600))
body.apply_impulse((180, -40), point=body.position)
body.apply_torque(2500)
body.apply_angular_impulse(120)
body.velocity = (120, 0)
body.angular_velocity = 90  # clockwise degrees / second
```

Forces and impulses are only valid on dynamic bodies. Gravity scale affects
only dynamic-body gravity. Collider friction and restitution are provided to
the solver as material properties.

## Events, sensors, and filtering

Subscribe using a collision-phase string or `CollisionPhase`; `unsubscribe`
returns whether a subscription was removed. Subscriptions are cleared when a
scene's world is disposed.

```python
from star_engine import CollisionPhase

token = scene.physics_world.subscribe(
    CollisionPhase.TRIGGER_ENTER,
    lambda event: print("entered:", event.object_a_id, event.object_b_id),
)
scene.physics_world.unsubscribe(token)
```

Phases include `collision_begin`, `collision_stay`, `collision_separate`,
`trigger_enter`, `trigger_stay`, and `trigger_exit`. Components can implement
`on_collision_enter(event)`, `on_collision_stay(event)`,
`on_collision_exit(event)`, `on_trigger_enter(event)`,
`on_trigger_stay(event)`, and `on_trigger_exit(event)`. Events include both
object and collider IDs, a STAR-coordinate normal and contact points, sensor
state, and solver impulse information where available. Pymunk callbacks only
collect STAR event data; user callbacks run after a fixed step, when it is safe
to destroy objects or transition scenes. `PhysicsWorld.defer(callable)` queues
an additional world mutation until that safe point.

`CollisionFilter(categories=..., mask=..., group=...)` uses 32-bit category
and mask bitfields. A pair interacts only when both masks accept the opposing
category. A shared, non-zero group suppresses collisions between that group;
different groups use the category/mask rule.

## Queries and diagnostics

Queries return immutable `PhysicsHit` values containing object ID, collider
ID, point, normal, distance, and ray fraction—not backend references:

```python
world = scene.physics_world
nearest_hits = world.query_point((100, 100), max_distance=8)
ray_hits = world.raycast((0, 0), (400, 300))
area_hits = world.query_aabb((20, 20, 100, 60))
circle_overlaps = world.overlap_circle((100, 100), 24)
box_overlaps = world.overlap_box((100, 100), (80, 40), rotation=15)
```

`world.diagnostics` reports active and sleeping bodies, substeps in the most
recent update, physics-update seconds, gravity, accumulator, and dropped time.
It measures the simulation/update work, not scene rendering or display
presentation.

## Debug rendering and demos

Call `world.debug_render(renderer, enabled=True)` from a scene render callback
or use `PhysicsDebugRenderer(world, enabled=True)`. It draws collider outlines,
sensor regions, body centers, latest contact points/normals, and configured
world bounds. Rendering respects the active renderer camera and does not
change its clip/camera state.

Run the interactive playground:

```powershell
python examples\engine\physics_playground.py
```

Use `1` / left-click for boxes, `2` / right-click for circles, `X` to remove a
spawned object, `G` to toggle physics debug rendering, `P` to pause/resume,
Space to apply an impulse to spawned bodies, and Up/Down to adjust gravity.
The playground includes static platforms with different materials, a sloped
segment, a moving kinematic platform, sensors, collision/trigger events,
spawning and removal.

Run the repeatable 100 / 500 / 1,000 body benchmark, including crowded
collisions, with:

```powershell
python examples\engine\physics_benchmark.py
```

It reports CPU/system, Python, Pygame CE, Pymunk versions and average, median,
and worst per-frame physics-only, headless-scene-render, and combined
update/render times. Results depend on hardware and should not be compared
without matching scenarios and settings.
