# STAR Language v1.0

STAR v1.0 packages the STAR Language interpreter and standard library.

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

## File icons and associations

### Windows Explorer

On Windows, `.st` source files can show the STAR logo icon in Explorer and
gain a "Run with STAR Language" context-menu command. The icon (`icon.ico`)
ships inside the `star_language` package.

Run the included PowerShell script once after installing STAR Language:

```powershell
.\register_star_file_type.ps1
```

It writes the file-type association under `HKEY_CURRENT_USER` (no administrator
rights needed) and detects the installed `star_language` folder automatically.
If the `star` executable is on your PATH, the context menu uses it; otherwise it
falls back to `python -m star_language run "%1"`.

A manual `.reg` file is also included (`register_star_file_type.reg`) for
environments where PowerShell is not available; edit its paths before use.

### Visual Studio Code

The `vscode-star-language/` folder contains a VS Code extension that:

* Recognises `.st` files as STAR Language (language id `star`)
* Shows the STAR logo icon next to `.st` files in the Explorer

**Install from source:**

1. Open the repository folder in VS Code
2. Press `Ctrl+Shift+P` → **"Extensions: Install from VSIX..."** — or simply open the `vscode-star-language` folder as a second workspace and press `F5` to launch an Extension Development Host with it loaded
3. Press `Ctrl+Shift+P` → **"File Icon Theme: STAR Language Icons"** to activate the icon theme

**Workspace settings** (`.vscode/settings.json`) already associate `*.st` with the
`star` language and `.vscode/extensions.json` recommends the extension.

## Syntax

Keywords and the comparison/logical phrases are case-insensitive; identifiers are case-sensitive. Use one statement per line. Indentation is optional and has no semantic meaning. `#` starts a comment through the end of the line.

```star
remember score as 10
remember player_name as "Alex"
remember alive as yes
set score to score + 5
change score by 1
show score
```

Values are integers, floating-point numbers, strings (single or double quoted), booleans (`yes`/`no`), and `nothing`. Integers are limited to 13,280 bits (about 4,000 decimal digits), and floating-point values must be finite. Arithmetic supports `+`, `-`, `*`, `/`, `%`, unary signs, and parentheses. `+` also concatenates two strings. Division produces a floating-point result.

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

## Example projects

See `examples/` for runnable STAR programs covering collections, functions, modules, error handling, text adventures, scheduling, search engines, hash chains, consensus simulation, graph analytics, compilers, task scheduling, neural networks, SAT solving, ray tracing, physics, symbolic math, B-tree databases, genetic algorithms, compression, and game-tree minimax.

## Examples list

| Example | Description |
|---------|-------------|
| `01_basics.st` | Variables, arithmetic, conditionals, loops |
| `02_functions.st` | Actions, parameters, recursion, closures |
| `03_collections.st` | Lists, dictionaries, iteration, mutation |
| `04_modules.st` | File imports, standard library, module scope |
| `05_error_handling.st` | Try/handle error, config loading |
| `06_text_adventure.st` | Interactive dungeon crawl (console input) |
| `07_task_manager.st` | Task/project management with persistence |
| `08_data_pipeline.st` | Multi-stage data processing (console input) |
| `09_transactional_database.st` | ACID-style transactional database |
| `10_pathfinding_engine.st` | Dijkstra and A* pathfinding |
| `11_stack_vm.st` | Stack-based virtual machine |
| `12_bank_simulation.st` | Queueing simulation |
| `13_search_engine.st` | Boolean search engine |
| `14_hash_chain.st` | Blockchain-style hash chain |
| `15_consensus.st` | Raft-like consensus simulation |
| `16_graph_analytics.st` | PageRank and clustering coefficient |
| `17_compiler.st` | Simple compiler to VM bytecode |
| `18_task_scheduler.st` | Deadline-aware task scheduler |
| `19_neural_net.st` | Neural network with backpropagation |
| `20_sat_solver.st` | DPLL SAT solver |
| `21_ray_tracer.st` | Ray tracer with Phong lighting |
| `22_physics_engine.st` | 2D rigid body physics |
| `23_symbolic_math.st` | Symbolic differentiation and simplification |
| `24_btree_database.st` | B-tree database with range scans |
| `25_genetic_algorithm.st` | Real-valued genetic algorithm |
| `26_compression.st` | LZ77 + Huffman compression |
| `27_minimax_game_tree.st` | Minimax with alpha-beta pruning |

Examples 06 and 08 require console input (`console.ask`) and are interactive demos.

## Standalone builds

The base STAR Language package has no game-engine dependency and runs anywhere Python 3.10+ runs. To build a standalone executable for your platform, use PyInstaller against the `star_language` entry point:

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile star_language/cli.py --name star
.\dist\star.exe --version
```

Optional engine extras (Pygame CE, Pymunk, STAR Studio) were removed from this open-source release; only the core STAR Language interpreter and standard library ship here.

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

In an interactive terminal, `star run` and `star debug` can suggest a close match for a misspelled variable or action name. Press `y` to use the suggested name for this run, or `n` to stop with the normal error. The source file is not changed; non-interactive runs do not prompt.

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

## Development

Run the automated suite using the installed Python interpreter:

```powershell
python -m unittest discover -s tests -v
```

See `examples\` for runnable programs, including `examples\01_basics.st`, `examples\03_collections.st`, `examples\04_modules.st`, and all 27 examples listed above.

Run the automated test suite with `python -m unittest discover -s tests -v`. STAR targets Python 3.10+ and uses platform-neutral Python and filesystem APIs; Linux/macOS execution has not been separately validated in this environment.
