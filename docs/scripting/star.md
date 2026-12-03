# STAR scripting

Attach a STAR script to a game object with `ScriptComponent`, or use
`game.add_script(handle, "scripts/example.st")`.

## Custom components and Inspector fields

A custom component is a project-confined `.st` script attached through
`ScriptComponent`; its behavior is STAR code executed by the Python engine.
Top-level `remember` declarations are per-instance Inspector fields. Supported
field values are STAR integers, numbers, strings, booleans, lists, and
dictionaries. Each script component has its own interpreter and field state.
Editors can read `component.editable_fields` and update a field with
`component.set_editable_field(name, value)`. Updates must use STAR-safe values
and preserve the declared value type (integer fields remain integers, for
example).

```star
remember speed as 5.0
remember label as "Patrol"

create action on_update(delta_time)
change speed by delta_time
end
```

Attach it in Python with
`game_object.add_component(ScriptComponent(engine.scripting, "scripts/patrol.st"))`.
See [the patrol component example](../../examples/engine/star_components/patrol.st)
for an update action that moves an object using an editable speed field.
The Studio HTML mockup can generate `.st` source, but downloading a file from
that standalone preview does not attach it to a running Python engine project.

Supported lifecycle callbacks:

- `on_create`
- `on_start`
- `on_update(delta_time)`
- `on_fixed_update(delta_time)`
- `on_collision(event)`
- `on_trigger_enter(event)`
- `on_trigger_exit(event)`
- `on_destroy`

Scripts use `use host module as alias` and call native actions with `do`.
Object references are opaque handles; raw Pygame/Pymunk/Python objects are not
exposed.
