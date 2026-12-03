# Python scripting

Python support is a trusted-code backend. Python scripts are **not sandboxed**.
Only run scripts from projects you trust.

```python
created = False

def on_create():
    global created
    created = True

def on_update(delta_time):
    host.transform.move(host.game.self(), 100 * delta_time, 0)
```

Python scripts receive:

- `engine` — the engine instance.
- `owner` — the attached game object, or `None`.
- `project_root` — project directory.
- `host` — validated engine module namespace for game, transform, scene,
  graphics, camera, input, physics, audio and particles.

Python scripts are selected by the `.py` file extension. Reload is supported,
but untrusted execution is not.
