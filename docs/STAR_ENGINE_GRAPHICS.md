# STAR Engine Graphics: Sprites and Camera

V0.4a adds cached-surface sprites and scene-level 2D cameras. It builds on the
V0.3 `AssetManager`, `Scene`, `GameObject`, `Transform`, and `Component`
systems; it does not introduce a second resource or object system.

## Sprites

Attach a `SpriteComponent` to an object. It loads the requested image through
the supplied `AssetManager`, so objects sharing a path reuse the cached
surface. Missing, invalid, or disallowed asset paths raise `AssetError` during
component attachment instead of silently drawing a placeholder.

```python
from star_engine import SpriteComponent

player.add_component(
    SpriteComponent(
        engine.assets,
        "player.png",
        anchor=(0.5, 0.5),
        origin=(0.5, 0.5),
        alpha=230,
        tint=(255, 220, 180),
    )
)
```

The object's world position, rotation, and scale are applied automatically.
`SpriteComponent` also exposes mutable `visible`, `flip_x`, `flip_y`, `alpha`,
`tint`, `scale`, and `rotation` properties. `anchor` identifies the normalized
image point placed at the object's world position; `origin` is the normalized
pivot used by rotation. Both range from `(0, 0)` to `(1, 1)`. A zero scale hides
the sprite for that draw; negative scale mirrors it.

The component keeps using a shared cached `pygame.Surface`; it never mutates
the cached image for tinting, alpha, flipping, scaling, or rotation.

## Sprite sheets and animation

`SpriteSheet` uses the existing `AssetManager` image cache and returns cached
Pygame subsurface views, not copied frame pixels. Coordinates are zero-based
`(column, row)`; frame indices are row-major.

```python
from star_engine import AnimationClip, AnimationPlayer, SpriteSheet

sheet = SpriteSheet(
    engine.assets, "character_sheet.png", 32, 40, columns=4, rows=3
)
idle = AnimationClip("idle", [0, 1, 2, 3], frame_duration=0.25)
walk = AnimationClip("walk", [4, 5, 6, 7], frame_duration=0.12)
player = AnimationPlayer(sheet, [idle, walk], max_delta_time=0.1)
player.play("idle")
```

`SpriteSheet.get_frame(column, row)` selects explicit coordinates and
`get_frame_by_index(index)` selects a row-major frame; invalid coordinates
raise `IndexError`. Frame width, height, grid size, and selected frame
definitions are validated. Each extracted frame is cached and shares pixel
storage with its source image.

`AnimationClip(name, frames, frame_duration=0.1, loop=True)` accepts integer
indices, `(column, row)` coordinates, or `AnimationFrame(reference, duration)`
definitions for per-frame timing. Clips are immutable and can be registered
with `AnimationPlayer.add_clip`. Playback is based on engine delta time, not
render frame counts. `max_delta_time` (default 0.1 seconds) caps each update's
catch-up interval; `speed` is a positive playback multiplier.

`play(name)` switches clips and preserves progress when the same clip is
already playing; pass `restart=True` to restart it. The player also provides
`pause`, `resume`, `stop`, `reset`, `is_playing`, `is_paused`, and
`is_finished`. A non-looping clip stops on its final frame and sets
`is_finished`; switching back with `play` starts it again.
`stop` resets to the first frame but retains the selected clip;
`reset` returns the current clip to its first frame without changing whether
playback is paused or stopped.

Attach both an existing `SpriteComponent` and an `AnimationComponent` to the
same object. The sprite must be attached first. The animation component
advances the player from its update delta and assigns the cached frame surface
to the sprite.

```python
from star_engine import AnimationComponent, SpriteComponent

character.add_component(SpriteComponent(engine.assets, "character_sheet.png"))
character.add_component(AnimationComponent(player))
```

## Camera2D

Assign at most one camera to a scene using `scene.camera`. A scene without a
camera retains the V0.1-V0.3 pixel-coordinate rendering behavior.

```python
from star_engine import Camera2D

camera = Camera2D(
    position=(0, 0),
    zoom=1.5,
    viewport=(0, 0, 800, 600),
    boundaries=(-1200, -900, 2400, 1800),
    follow_smoothing=0.18,
)
scene.camera = camera
camera.follow(player)
```

- `position`, `move(offset)`, `zoom` (positive multiplier), and `rotation`
  (degrees) control the view.
- `follow(game_object, smoothing=...)` follows the object's world position.
  Smoothing is a time constant in seconds; zero snaps directly. A destroyed
  target is cleared the next time the camera updates.
- `boundaries` is an optional `(x, y, width, height)` world rectangle. The
  camera center is clamped so the visible, rotated viewport remains inside it;
  if the viewport is larger than the bounds, the camera centers on that axis.
- `viewport` is an optional integer `(x, y, width, height)` screen rectangle.
  If omitted, the renderer surface is used. Camera rendering is clipped to the
  viewport.
- `world_to_screen(point)` and `screen_to_world(point)` convert coordinates.
  With the default full-surface viewport, conversions are available after the
  camera has rendered once or when `viewport_size=(width, height)` is passed.

The camera transforms renderer world operations as a unit: sprites, images,
rectangles, circles, and lines share the same position, zoom, rotation, and
viewport clipping. Camera rotation rotates sprite orientation and primitives.
Scene render hooks and components draw in world space. The engine's `draw`
callback runs after the active scene and stays screen-space. For an explicit
screen overlay during a scene render, use:

```python
with renderer.screen_space():
    renderer.draw_rect(12, 12, 100, 24, (0, 0, 0, 180))
```

## Demo

From the project root, install the engine extra if needed, then run:

```powershell
python -m pip install -e ".[engine]"
python examples\engine\sprite_camera_demo.py
```

Use WASD to move the cached player sprite through a gridded world; the camera
follows with smoothing and mouse-wheel input zooms the view. The example uses
the existing `examples\engine\assets\player.png`.

The separate animation demo uses a sprite sheet with idle, walking, and
running rows:

```powershell
python examples\engine\animation_demo.py
```

Use WASD to move and hold either Shift key to run. The character returns to
idle when movement stops.

## Render layers and opacity

Every scene starts with a `default` render layer at order `0`. Add named layers
with integer order values; lower orders draw first and higher orders draw on
top. Objects on the same layer sort by `draw_priority`, then sprite `depth`,
then their stable scene-creation order. Equal keys therefore never depend on
hash or component iteration order.

```python
scene.create_layer("background", -10, opacity=0.9)
scene.create_layer("actors", 0)
scene.create_layer("foreground", 10)
player = scene.create_object("Player", layer="actors", draw_priority=5)
sprite = player.add_component(SpriteComponent(engine.assets, "player.png", depth=2))

scene.get_layer("foreground").visible = False
scene.get_layer("actors").enabled = True
```

`RenderLayer.visible` and `enabled` both control whether its objects render.
`opacity` is a multiplier from 0 to 1 applied to all rendered components on
that layer. Layer configuration and sprite opacity/tint are applied during
drawing; cached source images and sprite-sheet frames are never modified.
`SpriteComponent.opacity` is a separate per-sprite multiplier. Use
`sprite.fade_to(0.2, 0.5)` to animate opacity over 0.5 seconds using update
delta time; a zero duration changes opacity immediately. `alpha` remains the
8-bit per-sprite alpha value and composes with sprite and layer opacity.
Primitive RGB/RGBA colors also support alpha compositing.

## Parallax backgrounds

Create `ParallaxBackground`, add `ParallaxLayer` surfaces, and assign it to
`scene.parallax_background`. Layers draw before the scene's world objects,
from back to front in insertion order, and are clipped to the camera viewport.

```python
from star_engine import ParallaxBackground, ParallaxLayer

background = ParallaxBackground(scene.camera)
background.add_layer(
    ParallaxLayer(far_surface, speed=(0.2, 0.15), repeat=True, scale=2)
)
background.add_layer(
    ParallaxLayer(near_surface, speed=(0.6, 0.4), repeat=True, opacity=0.8)
)
scene.parallax_background = background
```

Speed is a per-axis camera-relative scrolling multiplier: `0` stays fixed,
`1` tracks the camera, and intermediate/negative values move at different
rates/directions. `repeat=True` tiles the scaled image to cover the viewport.
Parallax scaling and opacity use transformed copies, preserving source/cache
surfaces.

## 2D drawing and text

`Renderer` supports filled and outlined rectangles, circles, ellipses,
polygons, lines, and images/sprites. Drawing methods continue to use world
coordinates inside a scene camera context; RGBA primitive colors composite
with existing pixels.

Text fonts are separate from `AssetManager` image resources:

```python
from star_engine import TextRenderer

text = TextRenderer(engine.renderer)
text.draw_text("Score: 100", 12, 12, size=22, color=(255, 255, 255))
```

TextRenderer caches Pygame system fonts by name, size, bold, and italic style.
Text is rendered to a temporary surface and uses the renderer's current
camera and layer-opacity context.

Run the layered scene demonstration with:

```powershell
python examples\engine\render_layers_demo.py
```

The demo combines repeated parallax scenery, a camera-following player, a
transparent foreground/effect layer, and a fading sprite. Use WASD to move
and F to fade the player.

## Particle system

`ParticleSystem` is a component that owns and updates many lightweight particle
records; effects do not create one `GameObject` per particle. Add the component
to a scene object, then register one or more immutable `ParticleConfig`
definitions:

```python
from star_engine import ParticleConfig, ParticleSystem

effects = scene.create_object("Effects")
particles = effects.add_component(ParticleSystem(max_particles=3000))
sparks = particles.add_emitter(
    ParticleConfig(
        emission_rate=40,
        max_particles=300,
        direction=-90,
        direction_variation=45,
        speed=120,
        lifetime=0.8,
        initial_size=5,
        final_size=0,
        initial_color=(255, 220, 100),
        final_color=(255, 60, 10),
        initial_alpha=255,
        final_alpha=0,
    ),
    position=(0, 0),
    seed=7,
    emitting=True,
)
sparks.pause()
sparks.resume()
sparks.stop()
particles.burst(sparks.config, 24, seed=9)
```

Continuous emitters preserve fractional emission across frames. Their
`max_particles` limit is per emitter; `ParticleSystem.max_particles` is the
shared cap. `ParticleSystem.clear()` removes active particles and releases
emitter capacity. `ParticleEmitter.destroy(clear_particles=True)` removes that
emitter and optionally its live particles. Destroying/removing the component
cleans up all its emitters and particles. A burst emitter can instead be
created directly with `ParticleSystem.burst(config, count, seed=...)`.

Particle configuration supports a rectangular `spawn_area`; direction and
speed; acceleration; lifetime, size, and color variation; start/end size,
color, alpha and rotation; angular velocity; and an optional Pygame `Surface`
texture. Numeric variation values are symmetric offsets around the configured
base value. A two-number spawn area is its width and height. The emitter's
position is an offset from its host object's world position. RGB/RGBA colors
are accepted; the interpolated color alpha and the separate `initial_alpha` /
`final_alpha` opacity transition multiply together.

Particle motion, aging, and emission use engine delta time. The system caps a
single update to `max_delta_time` (default 0.1 seconds) to avoid large visual
jumps after a stalled frame. The cap can be adjusted when constructing the
system. Camera transforms, viewport clipping, and host render-layer opacity
apply to the entire batch. The renderer reuses a transparent overlay and copies
textured surfaces before tinting or scaling, preserving cached source assets.

The reusable effect configurations in `examples/engine/particle_presets.py`
cover dust, rain, snow, sparks, smoke, magic, collectible bursts, and
explosions. Run the keyboard-controlled showcase from the project root:

```powershell
python examples\engine\particle_showcase.py
```

Keys 1-6 toggle continuous effects; 7 and 8 trigger collectible and explosion
bursts. For a repeatable headless update benchmark (no display or assets):

```powershell
python examples\engine\particle_benchmark.py
```

For the complete particle configuration, lifecycle, and limit reference, see
[STAR_ENGINE_PARTICLES.md](STAR_ENGINE_PARTICLES.md).
