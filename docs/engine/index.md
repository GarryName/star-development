# STAR Engine

STAR Engine is an optional Pygame CE/Pymunk 2D runtime. It preserves a clear
separation between scenes, objects, components, input, assets, rendering,
physics and audio.

## Run a script

```powershell
star-engine run MyGame
star-engine run examples\star_adventure\main.st
```

## Public package

Import engine types through `star_engine` or their implementation modules.
The API includes scenes, game objects, transforms, components, sprites,
cameras, animation, particles, physics, audio and profiling.

See the existing graphics, physics, input/assets, particles and audio guides
listed in `docs/STAR_ENGINE_ROADMAP.md`.

## Engine and settings

```python
from star_engine import Engine, EngineSettings

settings = EngineSettings(
    width=800,
    height=600,
    title="My Game",
    target_fps=60,
)
with Engine(settings, project_root="MyGame") as engine:
    engine.run(max_frames=600)
```

`Engine(...)` creates a Pygame window, renderer, scene manager, input manager,
asset manager, audio manager and scripting manager. Constructor parameters are
`settings=None`, `project_root=None`, `asset_directory="assets"`,
`script_max_steps=10000`, and `profiling=False`. Closed engines cannot run
again. `run(update=None, draw=None, on_event=None, *, max_frames=None)` returns
after window close or `max_frames`.

## Scenes and objects

`SceneManager.create_scene(name)`, `get_scene(name)`, `load_scene(scene)`,
`unload_scene(scene)`, `remove_scene(scene)`, `update(delta_time)` and
`render(renderer)` are implemented.

`Scene.create_object(name=None, *, active=True, parent=None, layer="default",
draw_priority=0)` creates a uniquely identified object. `get_object(identifier)`
accepts name or UUID. `find_objects(name)`, `destroy_object(obj,
recursive=False)`, `update(delta_time)` and `render(renderer)` are implemented.

`GameObject` exposes immutable `id`, mutable `name`, `active`,
`active_in_hierarchy`, `layer`, `draw_priority`, `destroyed`, `parent`,
`children`, `components`, `transform`, and `scene`.
Use `add_component`, `get_component`, `get_components`, `remove_component`,
`set_parent(parent, keep_world=True)`, `destroy(recursive=False)`.

## Transform and components

`Transform` exposes local/world `position`, `rotation`, `scale`, with
`translate`, `set_world_position`, `rotate`, `set_world_rotation`,
`set_world_scale`, `transform_point`, `inverse_transform_point`,
`look_at` and hierarchy-related properties where supported.

`Component` lifecycle is `on_create`, `on_start`, `on_update`,
`on_render`, `on_scene_load`, `on_scene_unload`, and `on_destroy`.
Components expose `enabled`, `game_object`, `started` and destroyed state.
The 50 built-in gameplay components for movement, collision, rendering, camera,
audio, timers, and scene orchestration are documented in
[Built-in Gameplay Components](./components.md).

## Rendering

`Renderer(surface)` provides `clear`, `draw_image`, `draw_sprite`, `draw_rect`,
`draw_outline_rect`, `draw_circle`, `draw_ellipse`, `draw_line`,
`draw_polygon`, `draw_particles`, `world(camera)`, `screen_space(camera?)`,
and `opacity(factor)`. Screen coordinate methods reject out-of-range values.

`Camera2D(position=(0,0), *, zoom=1.0, rotation=0.0, viewport=None,
boundaries=None, follow_smoothing=0.0)` provides `position`, `zoom`,
`rotation`, `viewport`, `boundaries`, `follow_smoothing`, `follow_target`,
`render_offset`, `move`, `follow`, `update`, `world_to_screen`, `screen_to_world`,
`viewport_rect`, and `is_point_visible`.

`SpriteComponent(assets, image_path, *, visible=True, flip_x=False,
flip_y=False, alpha=255, tint=None, origin=(0.5,0.5), anchor=(0.5,0.5),
scale=(1,1), rotation=0.0, depth=0.0, opacity=1.0)` exposes `image`,
`visible`, flipping, alpha, tint, origin, anchor, scale, rotation, depth,
opacity, `fade_to`, and `world_bounds`.

`SpriteSheet(asset_manager, image_path, frame_width, frame_height)` extracts
and caches frames; `AnimationClip(name, frame_indices, frame_duration=0.1,
loop=True)`, `AnimationPlayer(sheet)`, and `AnimationComponent(player)`
provide delta-time playback. Player controls include `add_clip`, `play`,
`pause`, `resume`, `stop`, `reset`, `update`, and state properties.

`RenderLayer(identifier, order, *, visible=True, enabled=True, opacity=1.0)`
provides stable active sorting and per-layer opacity.

## Input and assets

`InputManager` exposes keyboard held/pressed/released queries, mouse position,
button and wheel state, actions, listeners and `process_event`.
`AssetManager(project_root, *, asset_directory="assets")` resolves only
project-relative asset paths, caches Pygame surfaces, and provides
`load_image`, `resolve_asset_path`, `unload`, `unload_all` and cache counts.

## Particles

`ParticleConfig(...)` validates emission and transition configuration.
`ParticleEmitter(config, *, position=(0,0), seed=None, system=None)` provides
`start`, `stop`, `pause`, `resume`, `burst`, `destroy` and counts.
`ParticleSystem(*, max_particles=5000, max_delta_time=0.1)` owns emitters,
clears particles, updates and renders all particles and provides
`add_emitter`, `burst`, `clear`, `particle_count`, `emitters` and `particles`.

## Physics

`PhysicsWorld(scene, ...)` manages fixed-step Pymunk simulation, gravity,
bounds, fixed-step stepping, body registration, collision subscriptions,
query APIs and cleanup. `RigidBody2D(body_type=dynamic, *, mass=None,
velocity=(0,0), angular_velocity=0, gravity_scale=1, damping=0,
angular_damping=0, fixed_rotation=False, collision_filter=None)` provides
position/velocity/rotation properties and force/impulse controls.

Colliders: `BoxCollider(size, *, sensor=False, density=1.0, friction=0.5,
restitution=0.0, collision_filter=None)`, `CircleCollider(radius, ...)`,
`PolygonCollider(points, ...)`, `SegmentCollider(start, end, ...)`.
`CollisionFilter(categories=..., mask=..., group=0)`,
`PhysicsHit` and `CollisionEvent` are the validated query/event values.

## Audio

`AudioManager(asset_manager, settings=None)` initializes/shuts down the Pygame
mixer and owns cached sounds and streaming music. `Sound`,
`Music`, `AudioChannel`, `AudioGroup`, `AudioSource`, and `AudioListener`
provide playback, volume, fade, priority/group and positional controls.
Audio methods raise `AudioError` for mixer/device/resource failures.

## Profiling

`EngineProfiler(enabled=False, spike_threshold_ms=20.0)` is opt-in. It provides
`begin_frame`, `end_frame`, `measure(name)`, `statistics`,
`memory_snapshot`, `start_tracing`, `stop_tracing` and `reset`.
`Engine(..., profiling=True)` attaches the profiler.
