# Built-in Gameplay Components

STAR Engine ships 50 additional, attachable Python `Component` behaviors for
common 2D game logic. They run through the normal `GameObject` lifecycle and
are imported from either `star_engine` or `star_engine.components`.

```python
from star_engine import InputMover, SceneManager

scenes = SceneManager()
scene = scenes.create_scene("level")
player = scene.create_object("Player")
player.add_component(InputMover(engine.input, 220))
scenes.load_scene(scene)
```

Components that use input expect their action names to be bound on the supplied
`InputManager`. Physics behaviors require the object's `RigidBody2D` where
noted. Camera behaviors require a `Camera2D` assigned to the scene or passed to
the constructor. Audio behaviors take the engine's `AudioManager`; asset and
mixer errors are surfaced by the existing audio APIs.

## Movement and input

- `VelocityMover` — integrate constant world-space velocity.
- `RotateOverTime` — rotate at degrees per second.
- `ScaleOverTime` — interpolate scale with optional looping or ping-pong.
- `OscillatePosition` — sinusoidal two-axis motion around the initial position.
- `OscillateRotation` — sinusoidal rotation around the initial angle.
- `FollowTarget` — follow a `GameObject` with offset and exponential smoothing.
- `MoveToTarget` — move at a bounded speed and report arrival.
- `LookAtTarget` — point the object's positive X axis toward another object.
- `WaypointMover` — traverse world-space points, once or in a loop.
- `WrapWithinBounds` — wrap world coordinates across a rectangle's edges.
- `ClampWithinBounds` — constrain world coordinates to a rectangle.
- `InputMover` — move from four named, mapped input actions.
- `DashController` — set and restore rigid-body velocity for a timed dash.
- `JumpController` — apply a rigid-body impulse on an action press, optionally
  gated by a grounded predicate.
- `MouseAim` — rotate toward the mouse after camera coordinate conversion.
- `MouseFollower` — follow the projected world-space mouse position.
- `TeleportOnAction` — move to a configured world-space destination on press.

## Physics and collision

- `ConstantForce` — continuously apply force to a `RigidBody2D`.
- `ImpulseOnAction` — apply a one-shot rigid-body impulse from input.
- `VelocityDamping` — apply exponential linear and angular damping.
- `GroundSensor` — raycast in a configured direction and expose the nearest hit.
- `CollisionCounter` — count a selected collision or trigger phase.
- `CollisionListener` — call a function for matching collision events.
- `DestroyOnContact` — defer safe object destruction until a physics step ends.
- `Health` — track hit points, healing, death, and death subscribers.
- `DamageOnContact` — damage another object's `Health`, respecting its
  `Invulnerability` component.
- `Invulnerability` — expose a timed damage-immunity window.
- `RespawnPoint` — store and update a world-space checkpoint.
- `RespawnOnDeath` — restore health, position, and rigid-body velocity.

## Rendering and camera

- `TileMapComponent` — render a grid of indexed tiles from an image atlas.
  Supply `AssetManager`, a project-relative tileset path, a positive `(width,
  height)` tile size, and optional `{(column, row): tile_id}` cells. Tile IDs
  start at the atlas's top-left and advance left-to-right, then top-to-bottom.
  Tilemap objects use their transform as the grid's top-left origin; tiles are
  culled against the active camera.

```python
from star_engine import TileMapComponent

level.add_component(
    TileMapComponent(
        engine.assets,
        "tiles/terrain.png",
        tile_size=(16, 16),
        tiles={(0, 0): 0, (1, 0): 3},
    )
)
```

In STAR Studio, attach `TileMapComponent`, set a tileset image path relative to
`assets/`, choose the tile dimensions, and enter cells as
`column,row=tile_id; column,row=tile_id`.
- `SpriteFade` — start a `SpriteComponent.fade_to` transition.
- `SpriteBlink` — toggle sprite visibility for a bounded duration.
- `SpritePulse` — pulse sprite scale and restore the original scale on removal.
- `SpriteTintCycle` — interpolate through validated RGB/RGBA colors.
- `DepthFromY` — synchronize sprite depth to world Y for top-down sorting.
- `TextDisplay` — render cached camera-aware text from an object's position.
- `CameraFollow` — bind an object to the scene camera's follow target.
- `CameraShake` — apply a decaying transient offset to `Camera2D`.
- `CameraBounds` — apply camera world bounds and restore previous bounds on
  removal.
- `CameraZoomOnAction` — tween camera zoom on a mapped input action.
- `ParallaxLayerComponent` — register and unregister an image-backed
  `ParallaxLayer` with its scene.

## Audio

- `AudioOnAction` — play a sound asset from a mapped input action.
- `AudioOnCollision` — play a spatial sound for a selected physics phase.
- `AudioFadeOut` — fade an attached `AudioSource` channel on input.
- `MusicPlayer` — manage scene-scoped music playback and unload fading.

## Lifecycle and orchestration

- `TimedDestroy` — destroy the object after a duration.
- `TimerComponent` — run a callback once, with start, pause, and reset controls.
- `Cooldown` — provide a reusable timed `try_consume()` gate.
- `DestroyOutOfBounds` — destroy the object after it leaves a rectangle.
- `SceneTransitionOnAction` — load a registered scene on an input action.
- `ParticleBurstOnAction` — emit a configured burst from an attached
  `ParticleSystem`.

The components are ordinary Python runtime APIs; they do not execute STAR or
Python source from the Inspector. The standalone Studio feedback HTML is a
prototype and is not connected to these runtime instances, so this runtime
catalog is not yet exposed by its Add Component menu.
