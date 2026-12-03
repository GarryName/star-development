# STAR Engine Input and Assets API

V0.3 adds event-driven keyboard and mouse input plus a project-confined image
cache. Pygame CE handles platform events and decoding; these APIs do not poll
physical hardware directly, so input can be tested by submitting Pygame events.

## Input

Each `Engine` owns one `InputManager`, available as both `engine.input` and
`engine.input_manager`. The game loop polls Pygame's event queue once per frame,
resets transient state, updates the manager for each event, then dispatches the
existing `EngineEvent` callback. This preserves the V0.1 callback contract.

```python
engine.input.bind_action("move_left", ("a", "left"))
engine.input.add_event_listener(on_input_event)

def update(delta_time):
    if engine.input.is_action_down("move_left"):
        player.transform.translate(-200 * delta_time, 0)

    if engine.input.was_mouse_button_pressed(1):
        player.transform.world_position = engine.input.mouse_position
```

Keyboard queries:

- `is_key_down(key)` / `is_key_held(key)` report the current frame's held state.
- `was_key_pressed(key)` and `was_key_released(key)` report frame edges.
- Keys may be Pygame integer key codes or names such as `"w"`, `"space"`,
  `"left"`, and `"enter"`.
- `bind_action(name, keys)` maps one or more keys to an action.
  `is_action_down`, `was_action_pressed`, and `was_action_released` query it.
  `unbind_action(name)` removes a mapping.
- `keys_down` returns an immutable snapshot of held Pygame key codes.

Mouse queries:

- `mouse_position` is the latest `(x, y)` received from a mouse event.
- `mouse_delta` accumulates relative motion during the current frame.
- `is_mouse_button_down`, `was_mouse_button_pressed`, and
  `was_mouse_button_released` query a one-based button number.
- `mouse_buttons_down` returns an immutable snapshot of held buttons.
- `mouse_wheel` accumulates `(x, y)` wheel movement during the current frame.
  Pygame's flipped-wheel flag and legacy wheel buttons are normalized.
- Per-frame edge, delta, and wheel values reset before the next event batch;
  held keys and buttons persist until release. Window focus loss releases all
  held input.

`add_event_listener(callback)` receives each normalized `InputEvent` exactly
once. Its `kind` is one of `key_down`, `key_up`, `mouse_motion`,
`mouse_button_down`, `mouse_button_up`, `mouse_wheel`, `focus_lost`,
`focus_gained`, or `other`. `remove_event_listener(callback)` removes it and
returns whether it was registered. Callbacks run during event processing; an
exception is surfaced to the caller.

## Images and asset paths

Create `AssetManager(project_root, asset_directory="assets")` directly, or use
the instance already owned by an engine as `engine.assets`. Asset paths are
relative to the configured asset directory and must remain inside it, including
after symlink resolution. Absolute paths and traversal are rejected.

```python
image = engine.assets.load_image("player.png")
assert image is engine.assets.load_image("player.png")  # cached Surface
renderer.draw_image(image, 40, 60)
engine.assets.unload("player.png")
engine.assets.unload_all()
```

`load_image(path)` loads an image through Pygame CE and returns a cached
`pygame.Surface`. Repeated requests for the same resolved file return the same
surface. Missing, unsupported, or invalid assets raise `AssetError`, an
`EngineError` subclass. `unload(path)` removes one cache entry and reports
whether it was cached; `unload_all()` clears the cache. Closing an engine clears
its image cache automatically. A surface retained by application code remains
alive until that reference is released.

Set `project_root` and optionally `asset_directory` when constructing `Engine`
to anchor resource paths to a game project rather than the process working
directory:

```python
engine = Engine(project_root=project_path, asset_directory="assets")
```

## Example

From the repository root, run `python examples\engine\input_assets_demo.py`.
WASD moves the player image, clicking moves it to the cursor, and startup
reports whether the repeated image request reused the cached surface. The image
is stored in `examples\engine\assets\player.png`.
