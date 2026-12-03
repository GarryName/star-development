# STAR Language v1.0

STAR Technologies v1.0 packages the STAR Language interpreter, the 2D
STAR Engine and the STAR Studio desktop shell.

STAR is a small, independent programming language with an English-like syntax. The interpreter is written in Python; STAR programs are parsed and executed as STAR, never as Python code. It has no NVIDIA API requirement and no runtime dependencies.

## Install

From the project directory:

```powershell
python -m pip install -e .
```

Then run:

```powershell
star examples\hello_world.st
star run examples\variables.st
star check examples\conditions.st
star fmt examples\collections.st
star debug examples\hello_world.st
star docs
star repl
star --version
star --help
```

Module execution remains available:

```powershell
python -m star_language run examples\hello_world.st
```

If PowerShell or Command Prompt says `star` is not recognized, add the Python Scripts directory to your user PATH. For the standard per-user Python installation used on Windows, it is commonly:

```text
%APPDATA%\Python\Python314\Scripts
```

Find the actual scripts path for the active interpreter with `python -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"`. Add that exact directory to **User environment variables > Path**, open a new terminal, and retry. A virtual environment installation instead places `star.exe` in that environment's `Scripts` directory; activate it first.

## Syntax

Keywords and the comparison/logical phrases are case-insensitive; identifiers are case-sensitive. Use one statement per line. Indentation is optional and has no semantic meaning. `#` starts a comment through the end of the line.

```star
remember score as 10
remember player_name as "Alex"
remember alive as true
set score to score + 5
change score by 1
show score
```

Values are integers, floating-point numbers, strings (single or double quoted), booleans (`true`/`false`), and `null`. Integers are limited to 13,280 bits (about 4,000 decimal digits), and floating-point values must be finite. Arithmetic supports `+`, `-`, `*`, `/`, `%`, unary signs, and parentheses. `+` also concatenates two strings. Division produces a floating-point result.

Conditions use `is equal to`, `is not equal to`, `is greater than`, `is less than`, `is greater than or equal to`, or `is less than or equal to`. Logical precedence is `NOT`, then `AND`, then `OR`; arithmetic binds more tightly than comparisons.

```star
if score is greater than or equal to 10 AND alive
show "Still in the game"
otherwise
show "Game over"
end

repeat (3) times
show "Again"
end

repeat while score is less than 20
change score by 1
end

repeat until score is equal to 20
change score by 1
end
```

Actions can be defined with optional parameters, called with `do`, and return values usable in expressions:

```star
create action greet(name)
show "Hello, " + name
end
do greet("STAR")

create action double(value)
return value * 2
end
remember answer as double(21)
show answer
```

An action's local variables and parameters are scoped to that call; it can read and update existing global variables. Redeclaring a name in one scope is an error. Runtime diagnostics include source line and column. Conditions require booleans, arithmetic requires numbers (except string concatenation), and equality comparisons require matching types.

The default execution limit is 100,000 statement/loop steps. Change it with `star run FILE.st --max-steps 5000`.

## Collections

Lists and dictionaries can contain any STAR value, including nested collections. List items are comma-separated; dictionary keys are identifiers or quoted strings and entries may be separated by commas or new lines:

```star
remember inventory as ["sword", "shield", "potion"]
remember player as {
name: "Alex"
health: 100
inventory: ["sword", {"potion": 2}]
}
```

Read a list item with `list at index` or `list[index]`; indices are zero-based, non-negative integers. Read dictionary values with `player.name` or `player["name"]`. Dictionary keys are strings. Accessing a missing key, invalid index, or the wrong collection type reports a source-located error.

Update an existing list or dictionary item with `change target to value` (or `set target to value`). Numeric collection values can be adjusted with `change target by amount`; the target is evaluated only once.

```star
change inventory at 0 to "bow"
change player.health to 90
```

Dictionary property updates require the key to exist; updates do not silently create misspelled keys. Add to or remove the first matching value from a list with:

```star
add "map" to inventory
remove "shield" from inventory
```

Iterate over a collection using `repeat for each`. Lists yield values; dictionaries yield keys in insertion order. Iteration uses a snapshot of the collection's items/keys, so changing the source collection inside the loop does not change the current iteration count:

```star
repeat for each item in inventory
show item
end
```

Each collection literal evaluation creates a fresh list/dictionary. Assigning a collection variable to another variable shares the same mutable collection; mutations through either variable are visible through both. The iteration variable is local to each iteration.

## Modules

Import another STAR file with a quoted relative path and a namespace alias:

```star
use "modules/math.st" as math
show math.square(5)
show math.scale
```

Module-level variables and actions are accessed through the alias. Imported actions execute in their defining module's environment; imports can be nested and are cached after successful loading. Circular imports are rejected with an import diagnostic.

Import paths must be relative `.st` paths. Resolution is relative to the importing file, and the resolved path must remain inside the directory containing the entry `.st` program. Absolute paths, other extensions, missing files, and paths that escape that project directory are rejected. The interpreter API must be given the current source path to use imports; the CLI does this automatically.

## Standard library

Import standard modules explicitly:

```star
use math as m
use text as t
show m.square(5)
show t.uppercase("star")
```

The modules are `math`, `random`, `text`, `json`, `files`, `time`, `collections`, and `console`. Use `console.ask(prompt?)` to read a line of terminal input. Function names and signatures are documented by `star docs` and in [CLI_REFERENCE.md](CLI_REFERENCE.md). File functions are restricted to paths under the entry program directory; `files.read` and `files.write` are capped at 10 MiB.

## Example project

[STAR Table Blackjack](examples/blackjack/README.md) is a standalone interactive STAR project demonstrating the language features through v1.0, including module imports, collections, standard-library calls, error handling, and project-local save data. Run it with `star examples\blackjack\main.st`.

## STAR Engine STAR scripting

The optional STAR Engine package provides the Pygame CE window and game loop, primitive drawing, scenes, game objects, hierarchical transforms, lifecycle-managed components, keyboard/mouse input, safe cached image loading, sprite components, scene-level 2D cameras, sprite sheets, time-based sprite animation, ordered rendering layers, composited opacity, parallax backgrounds, cached-font text drawing, a delta-time 2D particle system, an optional Pymunk-backed physics API, and a complete optional Pygame CE mixer audio system. v1.0 also provides controlled STAR-script integration with isolated interpreters, project-confined scripts, source-located errors, lifecycle callbacks and opaque engine handles.

Install the engine dependency and editable project entry point:

```powershell
python -m pip install -e ".[engine]"
star-engine --version
star-engine
```

Starting `star-engine` opens the moving-shape demo until the window is closed. Verify audio initialization with `star-engine audio-check`. Run examples with `python examples\engine\moving_shape.py`, `python examples\engine\scenes.py`, `python examples\engine\input_assets_demo.py`, `python examples\engine\sprite_camera_demo.py`, `python examples\engine\animation_demo.py`, `python examples\engine\render_layers_demo.py`, `python examples\engine\particle_showcase.py`, `python examples\engine\physics_playground.py`, and `python examples\engine\audio_showcase.py`. The audio showcase controls are displayed in its window; its original synthesized sounds/music are licensed CC0 in `examples\engine\audio_assets\LICENSE.txt`. Audio installation, API, and file formats are documented in [docs/STAR_ENGINE_AUDIO.md](docs/STAR_ENGINE_AUDIO.md). Public input and asset APIs are documented in [docs/STAR_ENGINE_INPUT_ASSETS.md](docs/STAR_ENGINE_INPUT_ASSETS.md); graphics and particles in [docs/STAR_ENGINE_GRAPHICS.md](docs/STAR_ENGINE_GRAPHICS.md) and [docs/STAR_ENGINE_PARTICLES.md](docs/STAR_ENGINE_PARTICLES.md); physics in [docs/STAR_ENGINE_PHYSICS.md](docs/STAR_ENGINE_PHYSICS.md); the staged roadmap is in [docs/STAR_ENGINE_ROADMAP.md](docs/STAR_ENGINE_ROADMAP.md). The base `star-language` install does not require Pygame CE, Pymunk, or audio packages.

Run a STAR-scripted engine project directly:

```powershell
star-engine run examples\star_adventure\main.st
```

See [the STAR Adventure project](examples/star_adventure/README.md) and
[the STAR scripting API](docs/STAR_ENGINE_SCRIPTING.md).

### Performance profiling

Pass `profiling=True` to `Engine` to enable opt-in frame and memory diagnostics:

```python
engine = Engine(project_root=root, profiling=True)
engine.run(max_frames=600)
print(engine.profiler.statistics())
print(engine.profiler.memory_snapshot())
```

Run the repeatable headless object benchmark with:

```powershell
python examples\engine\performance_benchmark.py
```

The baseline, environment and limitations are recorded in
[docs/performance/BASELINE.md](docs/performance/BASELINE.md).

Particle emitter controls, limits, variation, time-step behavior and showcase
details are documented in [docs/STAR_ENGINE_PARTICLES.md](docs/STAR_ENGINE_PARTICLES.md).

Run the physics playground with `python examples\engine\physics_playground.py`;
it demonstrates rigid bodies, platforms, material settings, sensors, debug
rendering and object spawning. `python examples\engine\physics_benchmark.py`
measures physics and headless rendering at multiple body counts. See the
[physics API guide](docs/STAR_ENGINE_PHYSICS.md). Pymunk is included in the
optional `engine` extra; the base STAR Language package remains independent of
Pygame CE and Pymunk.

### Build a standalone Windows executable

From the project directory, install the engine build tools and create a single-file executable:

```powershell
python -m pip install -e ".[engine-build]"
python -m PyInstaller --noconfirm --clean --distpath dist-v1.0-final --workpath build-v1.0-final star-engine.spec
.\dist-v1.0-final\star-engine.exe --version
.\dist-v1.0-final\star-engine.exe audio-check
```

The verified v1.0 executable is `dist-v1.0-final\star-engine.exe`. It bundles the engine, Pygame CE (including its audio mixer backend), Pymunk and the STAR scripting bridge; users can run it without installing Python or those packages. `audio-check` initializes the audio device and confirms the packaged mixer; opening the executable starts the moving-shape window. Run `star-engine.exe run examples\star_adventure\main.st` from a project layout that includes that relative project. Rebuild on Windows for the Windows executable.

## Errors and debugging

Runtime errors can be handled without suppressing syntax errors:

```star
try
show 10 / 0
handle error as problem
show problem.message
show problem.line
end
```

Unhandled errors include line and column. `star debug FILE.st` traces each executed statement and visible variable values; `star run FILE.st --trace` enables tracing alongside normal execution. Action call frames appear for errors in debug mode.

## Formatting and static checks

`star fmt FILE.st` prints canonical formatting, `star fmt FILE.st --write` rewrites the file, and `star fmt FILE.st --check` checks whether formatting is current. `star check` parses and reports static diagnostics; `star analyze FILE.st` focuses on possible undefined names and duplicate declarations. Static undefined-name reports are warnings because some names are resolved dynamically at runtime.

## Embedding and engine interoperability

STAR core has no game-engine dependency. An embedding application may register controlled host functions:

```python
from star_language.host import HostAPI, NativeAction
from star_language.interpreter import Interpreter

host = HostAPI()
host.register_module(
    "engine",
    {"score": NativeAction(lambda args: 42, minimum_arguments=0, maximum_arguments=0)},
)
interpreter = Interpreter(host_api=host)
```

A STAR program can then `use host engine as game`. Native actions receive deep-copied STAR values and must return supported STAR values; they do not receive the interpreter environment or raw engine objects. STAR code can bind named actions to events using `use host events as events` and `events.bind(event_name, action_name)`; the host triggers them through `host.emit(event_name, values)`.

## Language and compatibility references

- [LANGUAGE_SPEC.md](LANGUAGE_SPEC.md) — implemented syntax and runtime semantics.
- [CLI_REFERENCE.md](CLI_REFERENCE.md) — commands, options, and exit codes.
- [COMPATIBILITY.md](COMPATIBILITY.md) — backward-compatibility policy.
- [BUILD_STATUS.md](BUILD_STATUS.md) — milestone and verification record.

## Development

Run the automated suite using the installed Python interpreter:

```powershell
python -m unittest discover -s tests -v
```

See `examples\` for runnable programs, including [collections.st](examples/collections.st) and [modules_demo.st](examples/modules_demo.st). The existing `1.py` STAR Agent is separate and remains unchanged.

Run the dependency-free microbenchmark with `python benchmarks\benchmark_interpreter.py`. AST slotting reduced the benchmark parse peak from 4,651 bytes to 2,764 bytes in the recorded Windows/Python 3.14 run; timing varies between runs. STAR targets Python 3.10+ and uses platform-neutral Python and filesystem APIs; Linux/macOS execution has not been separately validated in this environment.
