# Documentation Audit

## Verified sources

This audit distinguishes documentation status using the repository implementation,
not roadmap statements. Evidence is the corresponding Python source, tests and
CLI/Studio smoke commands.

| Area | Implemented | Verified status |
|---|---|---|
| STAR interpreter | Lexer/parser/interpreter/runtime and HostAPI | Implemented and covered by the language and engine suites |
| STAR CLI | `run`, `check`, `analyze`, `debug`, `fmt`, `repl`, `docs` | Implemented; help and direct tests available |
| Engine CLI | `demo`, `audio-check`, `run`, `create`, `check`, `build`, `--version`, `--help` | Implemented; project/export smoke verified |
| Project system | Manifest, scene JSON, project validation and build pipeline | Implemented; build copies project data and rejects secret/test/development paths |
| STAR Studio | Project dialog, docks, scene/file panels, basic script editor, viewport grid and runtime controls | Partially implemented shell; no real scene editing, inspector editing or physical rendering viewport |
| STAR scripting | STAR interpreter with engine HostAPI and lifecycle callbacks | Implemented |
| Python scripting | Trusted `.py` ScriptBackend with lifecycle callbacks | Implemented; not sandboxed |
| Zensical | Static documentation configuration and local build | Implemented and locally buildable |

## Not implemented or not verified

- Direct embedding of Pygame into the Qt viewport is not implemented.
- Studio selection, move/rotate/scale gizmos, inspector editing and drag-and-drop
  scene editing are not implemented.
- Studio variable inspection and breakpoint debugging are not implemented.
- Studio build/export integration exists only through the runtime service and
  project-service code; it does not expose a complete graphical build panel.
- The project scene JSON is a serialized scene description, but there is no
  verified Studio inspector-to-engine scene round trip.
- A clean Windows machine is the recommended final export test environment;
  the current automated build is a Windows/Python headless smoke test.

## Contradictions corrected

- V0.8 project/export is implemented, not merely planned.
- V0.9 profiling/optimisation is implemented.
- V1.0 is a launch in progress only to the extent of the release checklist.
- Engine package and runtime version is 1.0.0.
- STAR Studio is a functional application shell, not a complete Godot-like editor.
