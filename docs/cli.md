# CLI reference

## STAR CLI

Install:

```powershell
python -m pip install -e .
```

| Command | Purpose | Arguments |
|---|---|---|
| `star FILE.st` | Run; shorthand for `star run FILE.st` | file |
| `star run FILE.st` | Execute source | `--max-steps N`, `--trace` |
| `star check FILE.st` | Parse and static diagnostics | file |
| `star analyze FILE.st` | Analyze source | file |
| `star debug FILE.st` | Trace execution and action frames | `--max-steps N` |
| `star fmt FILE.st` | Print formatted source | mutually exclusive `--write` or `--check` |
| `star repl` | Multiline interactive prompt | none |
| `star docs` | Print standard-library reference | `--output PATH` |
| `star --version` | Print STAR Language version | none |
| `star --help` | Print command help | none |

Examples:

```powershell
star run examples\hello_world.st
star run examples\loops.st --max-steps 5000
star check examples\variables.st
star analyze examples\functions.st
star debug examples\modules_demo.st
star fmt examples\collections.st --check
star repl
star docs --output STAR_STDLIB.md
```

Exit codes: `0` success, `1` STAR/source/static/format failure, `2` CLI/file/read
or invalid limit failure.

## STAR Engine CLI

| Command | Purpose |
|---|---|
| `star-engine demo` | Open the moving-shape demo |
| `star-engine audio-check` | Initialize and report Pygame mixer settings |
| `star-engine run SCRIPT.st [--project-root ROOT]` | Run an entry script |
| `star-engine run PROJECT` | Run the project manifest entry script |
| `star-engine create NAME [--path LOCATION] [--language star|python]` | Create a project |
| `star-engine check PROJECT` | Validate manifest, entry script and scene |
| `star-engine build PROJECT [--output DIRECTORY]` | Export a Windows executable with PyInstaller |
| `star-engine clean PROJECT` | Remove `build`, `dist`, launcher and generated spec |
| `star-engine --version` | Print engine version |
| `star-engine --help` | Print command help |

`--project-root` confines scripts/assets to the selected project. `--max-frames`
is internal/test-only and hidden from normal help.

Examples:

```powershell
star-engine create MyGame
star-engine create MyPythonGame --language python
star-engine check MyGame
star-engine run MyGame
star-engine run examples\star_adventure\main.st --project-root examples\star_adventure
star-engine build MyGame --output dist
star-engine clean MyGame
star-engine audio-check
```

Engine CLI exits `0` on success and `1` for engine/project errors. Missing
optional Pygame/Pymunk/Studio dependencies return dependency-specific errors.

## STAR Studio CLI

```powershell
star-studio
star-studio MyGame
```

The optional argument is a project directory. No other Studio command-line flags
are implemented. PySide6 must be installed with the `studio` extra.
