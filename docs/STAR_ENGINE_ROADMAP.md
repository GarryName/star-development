# STAR Engine Architecture and Roadmap

## Architecture

STAR Engine is a separate `star_engine` Python package alongside `star_language`. The engine does not fork or modify the STAR interpreter.

The V0.1 foundation provides:

- `EngineSettings`: validated window size, caption, target frame rate, and background color.
- `Engine`: owns the Pygame CE window and lifecycle; calls update, draw, and event callbacks.
- `Renderer`: exposes only basic clear, rectangle, circle, and line drawing.
- `EngineEvent`: reports normalized quit events while retaining the backend event for Python examples.

V0.2 adds `SceneManager`, `Scene`, `GameObject`, `Transform`, and `Component`. Each engine owns a scene manager that updates and renders only its active scene. A scene switch unloads the old scene before loading the new one; reentrant switches from scene lifecycle hooks are rejected. Unloading preserves objects, while removing a scene destroys its objects.

Game objects have immutable unique IDs and names, a built-in transform, activation state, and an ordered component list. Names are unique within each scene; unnamed objects receive the next available `GameObject`, `GameObject (2)`, etc. Components receive `on_create` when attached, `on_start` once when first active in a loaded scene, `on_update` while active, and `on_destroy` when removed or destroyed. Deactivation and scene unloading pause updates but do not destroy components.

Transforms use immutable `Vector2` values and degrees for rotation. Local position, rotation, and scale compose through the parent hierarchy; parenting preserves world transforms by default. Destroying a parent detaches children and preserves their world transforms unless `recursive=True` is explicitly supplied. Circular and cross-scene hierarchies are rejected.

The bridge to STAR Language is intentionally not part of V0.2. The existing `star_language.host.HostAPI` registers typed native actions, copies values at the boundary, validates STAR-compatible return values, and converts host failures to source-located runtime errors. Future engine scripting should expose constrained IDs and primitive values through that API—not Python object references or another interpreter.

Engine tests use SDL's dummy video driver. `python examples/engine/scenes.py` demonstrates scene creation, transforms, components, and scene rendering.

V0.3 adds `InputManager` for event-driven keyboard and mouse state, configurable key actions, normalized input listeners, frame edges/deltas, and focus-loss release handling. `Engine` owns the manager and applies each event once before calling the existing V0.1 `on_event` callback. `AssetManager` confines relative image paths to a configured project asset directory, caches Pygame surfaces, supports unloading, and reports missing/invalid files as `AssetError`. `Renderer.draw_image` blits loaded surfaces. The API and interactive example are documented in [STAR_ENGINE_INPUT_ASSETS.md](STAR_ENGINE_INPUT_ASSETS.md); run `python examples/engine/input_assets_demo.py` for WASD movement and mouse click interaction.

Pygame CE is an optional dependency so installing STAR Language alone remains lightweight. Engine users install the engine extra:

```powershell
python -m pip install -e ".[engine]"
```

V0.4a adds `SpriteComponent`, which loads through the existing `AssetManager`,
and `Camera2D`, which is assigned to a scene. Scene rendering transforms
world-space sprites and primitives consistently; viewport clipping and an
explicit screen-space renderer context are provided. See
[STAR_ENGINE_GRAPHICS.md](STAR_ENGINE_GRAPHICS.md) for the public API and
`python examples/engine/sprite_camera_demo.py` for the integrated demo.

V0.4b adds cached sprite-sheet frame views, immutable animation clips,
delta-time `AnimationPlayer` controls, and `AnimationComponent` integration
with the existing sprite renderer. See the graphics guide and
`python examples/engine/animation_demo.py` for idle/walk/run playback.

V0.4c adds stable scene render layers, per-layer and per-sprite opacity,
delta-time sprite fades, reusable repeating parallax backgrounds, translucent
primitive drawing, and a font-cached text renderer. See the graphics guide
and `python examples/engine/render_layers_demo.py` for an integrated scene.

V0.4d adds component-owned particle emitters with deterministic variation,
delta-time motion and transitions, bounded emission, optional surface textures,
and batched camera-aware rendering. Preset effects and a keyboard-controlled
showcase are in `examples/engine/particle_presets.py` and
`python examples/engine/particle_showcase.py`; see the graphics guide for the
public API and benchmark command.

V0.5 uses optional Pymunk 7.4.0 behind STAR Engine-owned body, collider, event,
query, debug, and diagnostics APIs. Each scene owns a fixed-step physics world.
See [STAR_ENGINE_PHYSICS.md](STAR_ENGINE_PHYSICS.md) and run
`python examples/engine/physics_playground.py` for the integrated playground.

V0.6 adds a lazy, project-path-confined Pygame CE audio manager, cached sound
effects, streaming music, volume and fade controls, priority mixer channels,
groups, 2D attenuation/panning, source/listener components, audio callbacks,
and an interactive showcase. See [STAR_ENGINE_AUDIO.md](STAR_ENGINE_AUDIO.md)
and `python examples/engine/audio_showcase.py`.

V0.7 adds controlled STAR Language integration through isolated interpreter
instances and the existing HostAPI. Script components provide lifecycle
callbacks, fixed-update/collision callbacks, opaque object/resource handles,
project confinement, execution/source limits, source-located errors and
engine subsystem bindings. The `star-engine run <main.st>` command launches a
script entry scene; [STAR_ENGINE_SCRIPTING.md](STAR_ENGINE_SCRIPTING.md)
documents the API and `examples/star_adventure` is the collectible showcase.

V0.9a provides opt-in frame profiling, frame percentiles, memory/resource
snapshots and repeatable benchmark infrastructure. The implementation measured
before renderer/script/particle changes is documented in
[docs/performance/BASELINE.md](performance/BASELINE.md).
V0.9b adds bounded transformed-sprite caching and camera-viewport sprite
culling. V0.9c adds component lookup caching and particle-object reuse.

## Milestones

| Version | Scope | Status |
|---|---|---|
| V0.1 | Window, settings, game loop, delta time, quit events, primitive rendering, logging, moving-shape demo, headless tests | Complete |
| V0.2 | Scenes, game objects, transforms, components, object lifecycle | Complete |
| V0.3 | Keyboard/mouse input and safe, cached assets | Complete |
| V0.4a | Sprite rendering, scene cameras, viewport transforms and clipping | Complete |
| V0.4b | Sprite sheets, time-based animation clips and sprite component integration | Complete |
| V0.4c | Render layers, transparency, parallax and 2D drawing | Complete |
| V0.4d | Particle effects, emitter lifecycle, bounded updates and batched rendering | Complete |
| V0.5a | Scene worlds, rigid bodies, colliders and coordinate conversions | Complete |
| V0.5b | Fixed-step simulation, forces, collision resolution and transform sync | Complete |
| V0.5c | Collision/trigger events, filtering, queries and safe callback lifecycle | Complete |
| V0.5d | Debug rendering, playground, stability and performance measurements | Complete |
| V0.6a | Audio manager, mixer settings, cached sounds, safe asset loading | Complete |
| V0.6b | Streaming music, playback states, volume buses, fades and transitions | Complete |
| V0.6c | Prioritized channels, groups, positional audio, events and lifecycle | Complete |
| V0.6d | Original-asset showcase, stability tests and standalone backend packaging | Complete |
| V0.7 | Controlled STAR interpreter bridge and engine modules | Complete |
| V0.8 | Project configuration, validation, build and Windows export | Complete |
| V0.9 | Profiling, performance, memory/resource stability and diagnostics | Complete |
| V1.0 | Stable release, STAR/Python scripting, Studio, documentation, project/export workflows | Implemented; final verification in progress |

Each milestone is implemented and verified separately. V0.7 scripting, V0.8 project/export, V0.9 profiling and the V1.0 release baseline are all part of v1.0.
