# STAR Engine Particle System

V0.4d provides a component-owned 2D particle system. Each `ParticleSystem`
manages particle state in compact records; particles are not individual scene
objects or components.

## Create an emitter

Attach a system to a scene object and add an emitter:

```python
from star_engine import ParticleConfig, ParticleSystem

effects = scene.create_object("Effects")
system = effects.add_component(ParticleSystem(max_particles=3000))
emitter = system.add_emitter(
    ParticleConfig(
        emission_rate=30,
        max_particles=300,
        spawn_area=(12, 8),
        direction=-90,
        direction_variation=20,
        speed=50,
        speed_variation=10,
        acceleration=(0, 15),
        lifetime=1.2,
        lifetime_variation=0.2,
        initial_size=6,
        final_size=1,
        initial_color=(255, 210, 100),
        final_color=(255, 65, 15),
        initial_alpha=240,
        final_alpha=0,
    ),
    position=(0, 0),
    seed=123,
    emitting=True,
)
```

The emitter position is an offset from the host object's world position.
`spawn_area=(width, height)` samples uniformly inside a centered rectangle.
Direction is in degrees, with `-90` pointing up and `90` down in screen
coordinates. Numeric speed, lifetime, and size variation values are symmetric
offsets from their base values; sampled speed and size are clamped at zero,
and lifetime is kept positive. Direction variation is an absolute angle range.
Color variation independently adjusts RGB channels by a random amount up to
the configured integer; alpha is not randomized.

`ParticleConfig` also accepts an optional Pygame `Surface` texture, rotation,
and angular velocity. Textured records share that surface as read-only input;
the renderer copies it before tinting, scaling, or rotating. The final RGBA
color transition and the separate `initial_alpha` / `final_alpha` transition
multiply together.

## Runtime controls and limits

- `emitter.start()`, `stop()`, `pause()`, and `resume()` control continuous
  emission. `stop()` clears fractional emission carry; it does not remove live
  particles.
- `emitter.burst(count)` creates particles immediately and returns the count
  actually emitted.
- `emitter.destroy(clear_particles=False)` unregisters it. Pass `True` to
  remove its remaining particles too.
- `system.burst(config, count, seed=None)` is a one-shot convenience.
- `system.clear()` removes active particles and releases per-emitter capacity.
- `system.particle_count`, `system.particles`, `system.emitters`, and
  `emitter.particle_count` provide read access to current state.
- `ParticleConfig.max_particles` limits one emitter; `ParticleSystem`'s
  `max_particles` is the shared ceiling across all emitters.
- The system limits a single simulation/emission update to
  `max_delta_time` (default 0.1 seconds), preventing a stalled frame from
  causing large motion or emission jumps. Set this when constructing the
  component if a different catch-up cap is appropriate.

Motion and property transitions use engine delta time. Constant acceleration
uses the elapsed-time kinematic update, and emission preserves fractional
particle counts between frames. Supplying an emitter seed makes its random
variation reproducible.

The system renders as part of its host object's scene layer. Particles use the
same world-to-screen camera transform, viewport clip, and layer opacity as the
rest of the scene. The renderer batches into one reusable transparent overlay.

## Effects, showcase, and benchmark

Reusable configurations in `examples/engine/particle_presets.py` demonstrate
dust, rain, snow, sparks, smoke, magic, collectible bursts, and explosions.
Launch the interactive showcase:

```powershell
python examples\engine\particle_showcase.py
```

Keys 1-6 toggle continuous effects; keys 7-8 create collectible and explosion
bursts. Run the headless update benchmark with:

```powershell
python examples\engine\particle_benchmark.py
```

The benchmark does not include rendering and its rate depends on the machine
and Python build. See the repository BUILD_STATUS.md for the recorded
run associated with this release.
