# STAR Engine V0.7 Scripting

V0.7 runs `.st` entry scripts through the existing STAR interpreter. Each script
component owns an isolated interpreter and `HostAPI`; scripts cannot receive
Python objects or call Python modules. The scripting manager issues opaque,
manager-validated object and resource handles.

## Running scripts

```powershell
star-engine run path\to\project\main.st
star-engine run path\to\project\main.st --project-root path\to\project
```

The project root defaults to the entry script's directory. Script and asset
paths are confined to that project. Script files must use `.st`.

## Lifecycle

Attach a script to an object with `ScriptComponent` in Python or
`game.add_script(handle, "scripts/example.st")` in STAR.

```star
use host game as game
use host transform as transform

create action on_create
do transform.set_position(game.self(), 100, 100)
end

create action on_start
show "ready"
end

create action on_update(delta_time)
do transform.move(game.self(), 100 * delta_time, 0)
end

create action on_destroy
show "closing"
end
```

Supported callbacks are `on_create`, `on_start`, `on_update`,
`on_fixed_update`, `on_collision`, `on_trigger_enter`, `on_trigger_exit`, and
`on_destroy`. Callback and top-level execution use the configured
`script_max_steps` limit.

## Host modules

Import modules only with `use host module as alias`, and invoke native actions
with `do`.

| Module | Common actions |
|---|---|
| `game` | `self`, `create_object`, `destroy_object`, `find_object`, `find_objects`, `add_script`, `call`, `set_active`, `is_active`, `name` |
| `transform` | `position`, `set_position`, `set_world_position`, `move`, `rotation`, `set_rotation`, `rotate`, `scale`, `set_scale` |
| `scene` | `active_name`, `create`, `switch`, `create_layer` |
| `graphics` | `set_sprite`, `set_visible`, `set_opacity`, `set_tint`, `draw_text`, `draw_rectangle`, `set_layer`, `add_animation`, `play_animation`, `animation_state` |
| `camera` | `position`, `set_position`, `move`, `set_zoom`, `follow`, `stop_following` |
| `input` | `is_key_down`, `was_key_pressed`, `was_key_released`, mouse position/button/wheel queries |
| `physics` | `add_body`, `add_box_collider`, `add_circle_collider`, `apply_force`, `apply_impulse`, `velocity`, `set_velocity`, `set_gravity`, `set_enabled`, `raycast` |
| `audio` | sound/music playback, volumes, fades, groups and positional playback |
| `particles` | `create_emitter`, `start`, `stop`, `burst`, `destroy` |

Arguments and return values are deep-copied or validated STAR values. Lists and
dictionaries are accepted as safe data. Raw Pygame surfaces, Pymunk objects,
Python callables and engine objects are not exposed.

## Script safety

- Script paths remain below the configured project root.
- Source and execution limits reject oversized or non-terminating scripts.
- Object handles become invalid after destruction.
- Resource handles are restricted to their resource type and owner.
- Imports use the interpreter's existing project-confined module rules.
- Host failures are converted to source-located `ScriptError` values.
- Scene transitions requested by scripts are queued and applied after frame
  scene updates.
