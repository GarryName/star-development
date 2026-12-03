# STAR Technologies - Beginner-First Studio Review Bundle

# SOURCE: BUILD_STATUS.md

# STAR Language Build Status

## Current baseline

- Python: 3.14.7 on Windows.
- Package: `star-language` 1.0.0; standalone `star` entry point is preserved.
- Package: `star-engine` runtime version 1.0.0.
- Package: `star-studio` application version 1.1.0.
- Most recent full suite before module work: 42 tests passed.
- Latest complete project suite before V0.3: 146 tests passed; the Blackjack project also passes its 5 dedicated integration tests.
- Documentation reconciliation complete: README, LANGUAGE_SPEC EBNF, roadmap, and launch-readiness references updated to v1.0; host imports and collection mutation represented in the EBNF; temporary Zensical template navigation removed.
- STAR Studio 1.1 current native workspace: PySide6 desktop UI, forest-charcoal surfaces,
  mint/emerald accent, compact controls, Scene Tree and Inspector docks, a larger
  2D Scene tab, a separate Star Script tab, and one bottom dock for Assets,
  Output, Problems, and Profiler. The browser-based ZIP was used as a visual
  reference only; its React/Streamlit frontend was not copied into the app.
- Latest regression suite after the Studio workspace rework: **312 tests, 311 passed, 1 skipped** (symlink — environment limitation).
- Existing STAR Studio executables predate the current workspace rework and have not been rebuilt for this UI.
- STAR Studio editor (Priority 2): SceneModel editable project scene model, undo/redo command stack, off-screen Pygame render-target viewport, object selection with selection highlighting, move/rotate/scale gizmos, editable inspector with component property editing, object creation/removal/renaming/reparenting, scene serialization/reload via project scene JSON. All edits mutate the actual project scene model; no SDL window embedded in Qt.
- STAR Studio playback (Priority 3): in-process headless RuntimeService with Play/Pause/Resume/Stop/Restart, runtime error capture with source locations, and actual EngineProfiler output; editor state kept separate from runtime state.
- Release validation: project export pipeline and source-level Studio verification are complete; a physical Windows desktop launch and latest-source executable rebuild remain release tasks.

## Milestones

| Version | Status | Notes |
|---|---|---|
| v0.2 Collections | Complete and audited | Lists, dictionaries, nested values, indexing, updates, list mutation, collection loops, and strict deep equality are covered by tests. |
| v0.3 Module system | Complete | Relative `.st` imports, namespaces/aliases, module variables and actions, successful-load caching, circular import detection, parse/load errors, project-root path confinement, and CLI module execution implemented and tested. |
| v0.4 Language improvements | Complete | Lexical call environments, recursion, optional parameters/defaults, loop control, null, interpolation, strict short-circuit boolean expressions. |
| v0.5 Standard library | Complete | Controlled math/random/text/json/files/time/collections/console modules; file access confined to project root with size limits and secret-path exclusions. |
| v0.6 Error handling/debugging | Complete | Runtime try/handle, structured error details, action frames, value tracing and debug command. |
| v0.7 Developer tooling | Complete | AST formatter, basic static analyzer, multiline REPL, generated standard-library docs, and CLI tools. |
| v0.8 Engine interoperability | Complete | HostAPI module/action registration, copied value boundary, error conversion, event binding and emission. |
| v0.9 Performance | Complete and measured | Repeatable stdlib benchmark. AST/token slots reduced parse peak from 4,651 to 2,764 bytes (~40.6%); timing varied, so no execution-speed claim or VM was added. |
| v1.0 Stable release | Complete | Language/CLI specifications, compatibility policy, usage docs, examples, package version 1.0.0, and regression suite. |

## Verification

- Test baseline before v0.4: 54 tests passed.
- Original v1.0 release suite: 102 tests passed using Python 3.14.7.
- Current regression suite after the implementation audit: 146 tests passed before V0.3.
- `python -m pip install -e .`: succeeded for version 1.0.0.
- Python compile check: passed for the interpreter, tests, and benchmark modules.
- Windows `star.exe` verified at `C:\Users\vahra\AppData\Roaming\Python\Python314\Scripts\star.exe`; direct execution, `--version`, `run`, `check`, and `fmt --check` succeeded.
- v1 showcase and module example both execute successfully through the installed command.
- STAR Table Blackjack is included at `examples/blackjack`; its 5 isolated deterministic game integration tests and optional host event example pass.
- All `.st` examples pass syntax checks and execute through the installed CLI; the Blackjack files also pass formatting checks.
- Windows is the verified platform. Linux/macOS use standard Python APIs but were not available for execution verification.

## STAR Engine

- V0.1 through V0.6d architecture and staged milestones: [docs/STAR_ENGINE_ROADMAP.md](docs/STAR_ENGINE_ROADMAP.md).
- V0.1 through V0.6d are implemented: Pygame CE window/loop, scenes, objects, components, input/assets, sprite/camera/animation/render layers, parallax/drawing/particles, optional Pymunk physics, and optional mixer audio with cached effects, streaming music, groups, prioritized channels, fades, positional sound, lifecycle hooks and callbacks.
- The editable project uses `python -m pip install -e ".[engine]"`; Pygame CE 2.5.8 and Pymunk 7.4.0 were verified on Python 3.14.7/Windows. Audio introduces no new dependency: it uses Pygame CE already included in the optional engine extra. A clean `import star_language` did not import Pygame; package metadata lists Pygame CE and Pymunk only under optional extras.
- V0.2 added 17 headless scene/object tests. V0.3 adds deterministic headless keyboard/mouse and asset tests. The full suite passes: 166 tests, with one symlink traversal test skipped because this account cannot create symbolic links; ordinary traversal rejection is tested.
- V0.3 validation passed: `python -m compileall -q star_engine tests examples\engine`, engine CLI version/help, one-frame headless V0.1 and V0.2 demos, and the synthetic input/assets demo.
- Rebuilt and launched the standalone executable successfully. The V0.3 build is at `dist-v0.3\star-engine.exe` because the existing `dist\star-engine.exe` was held open by a running engine instance; that original process was left untouched. The rebuilt executable reports version 0.3.0, displays help, and starts its default demo under SDL's dummy video driver.
- V0.4a adds camera and sprite tests plus `examples\engine\sprite_camera_demo.py`. Final verification: `python -m unittest discover -s tests -q` ran 175 tests successfully (one symlink test skipped because this account cannot create symlinks); `python -m compileall -q star_engine tests examples\engine` passed; `python -m star_engine --version` reports 0.4.0; the sprite/camera demo completed two headless frames.
- Graphics API details: [docs/STAR_ENGINE_GRAPHICS.md](docs/STAR_ENGINE_GRAPHICS.md). The standalone executable has not been rebuilt for V0.4a and therefore remains the V0.3 binary documented above.
- V0.4b adds `SpriteSheet`, `AnimationFrame`, `AnimationClip`, `AnimationPlayer`, and `AnimationComponent`, plus `examples\engine\animation_demo.py` and its generated character sprite sheet. Final verification: `python -m unittest discover -s tests -q` ran 184 tests successfully (one symlink test skipped because this account cannot create symbolic links); `python -m compileall -q star_engine tests examples\engine` passed; `python -m star_engine --version` reports 0.4.1; the animation demo completed three headless frames.
- V0.4c adds configurable render layers, stable object/depth sorting, layer and sprite opacity, delta-time fades, cached parallax layers, alpha-composited drawing primitives, and `TextRenderer`. Final verification: `python -m unittest discover -s tests -q` ran 193 tests successfully (one symlink test skipped because this account cannot create symbolic links); `python -m compileall -q star_engine tests examples\engine` passed; `python -m star_engine --version` reports 0.4.2; the layered demo completed three headless frames.
- Interactive input is tested with synthetic Pygame events. The graphical examples have not been visually inspected on a desktop. Historical one-file executable: `dist\star-engine.exe`; V0.5 and V0.6 builds use separate release directories below.

V0.4d adds `Particle`, `ParticleConfig`, `ParticleEmitter`, and `ParticleSystem`; supports bounded continuous/burst emission, deterministic variation, acceleration, lifetime/size/color/alpha transitions, optional textured particles, emitter pause/resume/cleanup, and batched camera-aware rendering. Presets cover dust, rain, snow, sparks, smoke, magic, collectible and explosion effects. Final verification: `python -m unittest discover -s tests -q` ran 208 tests (207 passed; one symlink test skipped because this account cannot create symlinks); `python -m compileall -q star_engine tests examples\engine` passed; `python -m star_engine --version` reports 0.4.3; the keyboard showcase completed two headless frames. The headless benchmark updated 3,000 particles for 120 frames (360,000 updates) in 1.677 seconds, about 214,658 particle updates/second on this Windows/Python 3.14.7/Pygame CE 2.5.8 environment; rendering is excluded.

### STAR Engine V0.5 complete

- Pymunk 7.4.0 was evaluated: the PyPI release provides a CPython 3.14 Windows x64 wheel; metadata requires `cffi>=2.0.0` on Python 3.14; its project license is MIT. Installed with the new optional `engine` extra and verified a deterministic 60-step simulation. See [docs/STAR_ENGINE_PHYSICS.md](docs/STAR_ENGINE_PHYSICS.md).
- Implemented scene-owned physics worlds, coordinate conversion, rigid body and four collider types, fixed-step simulation, body activation, force/impulse/torque controls, transform synchronization/interpolation, collision and trigger events, filters, queries, debug rendering, and physics diagnostics.
- Verification: `python -m unittest discover -s tests -q` ran 240 tests successfully (one symlink test skipped because this account cannot create symbolic links); `python -m compileall -q star_engine tests examples` passed; `python -m star_engine --version` reports 0.5.0; physics playground completed two headless frames; six benchmark scenarios completed.
- Benchmark environment: Windows 11, Python 3.14.7, Pygame CE 2.5.8, Pymunk 7.4.0, Intel64 Family 6 Model 154, 12 logical processors. Average/median/worst milliseconds per frame, 15 warmup frames excluded (165 measured); physics-only update / headless scene rendering / total:
  - Spaced 100: 6.154/5.013/19.010 / 4.200/3.419/14.025 / 10.754/10.102/24.161.
  - Spaced 500: 178.924/217.289/264.384 / 46.703/52.779/64.513 / 229.612/274.453/325.097.
  - Spaced 1,000: 292.818/309.308/487.985 / 108.097/107.464/133.218 / 409.795/425.299/629.647.
  - Crowded 100: 25.064/12.565/79.123 / 11.085/10.912/16.110 / 37.118/24.722/91.751.
  - Crowded 500: 132.321/145.375/213.259 / 50.698/55.354/92.021 / 187.192/205.609/273.258.
  - Crowded 1,000: 62.191/61.937/102.801 / 32.425/31.692/51.814 / 97.974/96.708/155.963.
- Built `dist-v0.5-final\star-engine.exe` with PyInstaller 6.22.3 (29,316,473 bytes), using the scoped collection spec to avoid pulling in Pymunk tests and unrelated optional packages. Archive inspection confirms `star_engine.physics`, all physics modules, Pymunk and its native `_chipmunk.pyd` are bundled. The executable reports version 0.5.0, prints help, and its moving-shape demo started successfully under SDL's dummy video driver. Existing `dist\star-engine.exe` was not overwritten.

### STAR Engine V0.6 complete

- Implemented `star_engine.audio` with `AudioSettings`, `AudioManager`, cached `Sound`, streaming `Music`, STAR-owned `AudioChannel`, shared `AudioGroup`, immutable audio events, `AudioSource`, and `AudioListener`. The Pygame mixer is lazy by default, configurable, project-path-confined, explicitly stoppable/unloadable, and shut down with its owning engine. Concurrent manager ownership of Pygame's global mixer is rejected with a clear error.
- Added sound/music/effect/master volume, per-sound volume, loop/fade/pause/resume and sequential music fade transitions, channel allocation/priority/reuse, overlap suppression, group volume/mute, 2D linear distance attenuation/stereo panning, source/listener components, scene unload/reload behavior, callbacks, and the `star-engine audio-check` diagnostic.
- Showcase at `examples\engine\audio_showcase.py` uses four original generated WAV assets under CC0 1.0; license: `examples\engine\audio_assets\LICENSE.txt`.
- Verification on Windows 11 / Python 3.14.7 / Pygame CE 2.5.8: `python -m unittest discover -s tests -q` ran 261 tests successfully (one symbolic-link traversal test skipped because the account cannot create symbolic links); `python -m compileall -q star_engine tests examples` passed; `python -m star_engine --version` reports 0.6.0; CLI help and `audio-check` succeeded. The audio showcase completed three headless frames; tests exercised playback, cache/unload cycles, music streaming/transition/pause/fade, channel exhaustion/priorities, groups, callbacks, spatial attenuation/panning, scene lifecycle, repeated mixer startup/shutdown, and unavailable-device handling. All automated audio tests use SDL's dummy audio driver; physical speakers were not required.
- Rebuilt `dist-v0.6-final\star-engine.exe` with PyInstaller 6.22.3 (29,358,431 bytes). Archive inspection confirmed `star_engine.audio.*`, Pygame mixer and mixer-music extensions, SDL2_mixer DLLs, Pymunk and `_chipmunk.pyd`. The packaged EXE reports 0.6.0, prints help, passed `audio-check` using SDL's dummy audio driver, and remained responsive during a four-second headless demo smoke test. Existing `dist\star-engine.exe` and V0.5 binaries were left untouched.

### STAR Engine V0.7 complete

- Implemented isolated `.st` script runtimes on top of the existing interpreter and `HostAPI`.
- Added `ScriptManager`, `ScriptRuntime`, `ScriptComponent`, source-located `ScriptError` conversion, manager-wide parsed-source caching, per-script execution limits, and opaque object/resource handles.
- Added lifecycle callbacks (`on_create`, `on_start`, `on_update`, `on_fixed_update`, collision and trigger callbacks, `on_destroy`) and reload/subscription refresh behavior.
- Added constrained STAR host modules for game objects, transforms, scenes, graphics, cameras, input, physics, audio and particles.
- Added `star-engine run <script.st> [--project-root ...] [--max-frames ...]`, project-relative script confinement and deferred scene transitions.
- Added [docs/STAR_ENGINE_SCRIPTING.md](docs/STAR_ENGINE_SCRIPTING.md) and a mostly `.st` [STAR Adventure](examples/star_adventure/README.md) collectible project with menu, adventure and completion scenes.
- Updated the PyInstaller specification to collect V0.7 scripting modules.
- Final verification: `python -m unittest discover -s tests -q` ran 286 tests successfully (285 passed, 1 symlink test skipped); `python -m compileall -q star_language star_engine tests examples` passed; targeted scripting tests ran 25 successfully; the STAR Adventure completed 3 headless frames through Python and the packaged executable.
- Direct gameplay-script smoke verification loaded and updated the adventure scene for one frame, executing the menu-independent player, camera, gem, particle, and HUD bindings successfully.
- Headless benchmark for 100 scripts × 120 frames × 12,000 callbacks: 0.084 seconds elapsed, 0.698 ms/frame average; callback time 0.060 seconds, cached script loading 0.098 seconds, aggregate reported parse time 0.279 seconds on the 100-script temporary project.
- Rebuilt `dist-v0.7-final\star-engine.exe` with PyInstaller 6.22.3 (29,462,621 bytes). The executable reports 0.7.0, prints help, initializes the dummy-audio backend, and runs the STAR Adventure for 3 headless frames with SDL's dummy video/audio drivers.

### Authoritative STAR Technologies status

#### Implemented and verified

- STAR Studio beginner-first UX: Make a New Game/Open a Game wording,
  STAR (Recommended) project choice, plain-English welcome examples, and
  guided STAR code starters. The welcome screen hides editor docks until a
  project opens; the editor then shows the scene, assets, and Inspector directly.

- STAR Studio 1.1 visual overhaul: branded welcome, project examples, centralized theme,
  viewport header and grid/zoom controls. The 2D Scene and Star Script are
  workspace tabs; the scene view is not squeezed by a permanent script split.

- Current design retains the SVG icon system, scene editing, runtime-aware
  controls, keyboard shortcuts, and undo/redo. Earlier visual iterations used
  blue accents and a permanently split viewport/script area; those are
  historical and are no longer the current workspace layout.

- STAR Language v1.0 package, CLI and interpreter.
- STAR Engine runtime version 1.0.0: scenes, objects, components, input, assets,
  sprites, cameras, animation, layers, particles, physics and audio.
- V0.8 project manifests, scene JSON, project validation and build/clean/export commands.
- V0.9 opt-in profiler, benchmark framework and object/render/component/particle optimizations.
- STAR and trusted `.py` script backends through a shared backend registry.
- STAR Studio 1.0: project manager, scene/filesystem/inspector/output/profiler
  docks, script editor with syntax highlighting, off-screen Pygame render-target
  viewport, object selection with highlighting, move/rotate/scale gizmos,
  editable inspector with component property editing, object creation/removal/
  renaming/reparenting, scene serialization/reload, undo/redo, and in-process
  playback (Play/Pause/Resume/Stop/Restart) with error capture and profiler.
- Zensical documentation source and local build.
- Export collection recursively includes project files while excluding test,
  build, secret, private-key and symlinked inputs.

#### Verified results

- Current full suite: 312 tests, 311 passed, 1 environment-dependent symlink skip.
- STAR Studio focused UI suite: 10 tests passed, including project dock visibility,
  workspace tabs, component-add availability, and viewport rendering.
- `python -m compileall -q star_studio tests` passed.
- Zensical documentation build completed with no issues after the Studio manual update.
- Off-screen render-target grid/axis/object rendering crash fixed and regression tested.

- Previous Studio 1.1 off-screen resize smoke: 1536x960, 1366x768 and 1280x720 passed.
- Project export smoke build produced a Windows executable.
- `dist-v1.0-final\star-engine.exe` is 29,495,208 bytes and reports STAR Engine 1.0.0.
- Headless STAR Adventure and off-screen Studio smoke tests passed.
- Benchmarks are recorded, but no guaranteed FPS claim is made.

#### Not complete or not verified

- Desktop visual inspection and a standalone rebuild for the current workspace are pending. The existing `dist-v1.1-final/STAR Studio.exe` is from an earlier UI revision.
- Third-party licence review complete:
  - PySide6 6.12.0 — LGPL v3 (linking permitted; must provide object files for relinking if statically linked)
  - Pygame CE 2.5.8 — MPL-2.0 (source available, modifications must be disclosed)
  - Pymunk 7.4.0 — MIT License (permissive)
- Final clean-Windows audio/save/asset verification pending (requires fresh Windows environment).
- Breakpoint debugging and variable inspection remain deferred (Debugger panel documents this limitation).

## Current module import rules

- Paths are relative to the importing file and must resolve inside the entry program's directory.
- Only `.st` files are importable; absolute paths are rejected.
- Module namespaces expose module-level values and actions.
- Successfully executed modules are cached; circular imports fail clearly.
- No dependencies or unrelated source changes were introduced.

---

# SOURCE: CLI_REFERENCE.md

# STAR CLI Reference

Install the project with `python -m pip install -e .`; activate the virtual environment if used.

| Command | Behavior |
|---|---|
| `star FILE.st` | Execute a STAR file. |
| `star run FILE.st` | Execute a STAR file. |
| `star run FILE.st --max-steps 5000` | Set the execution limit. |
| `star run FILE.st --trace` | Trace statements and visible values. |
| `star check FILE.st` | Parse and run basic static diagnostics. |
| `star analyze FILE.st` | Report possible undefined names and duplicate declarations. |
| `star debug FILE.st` | Trace execution and show action frames on error. |
| `star fmt FILE.st` | Print canonical formatting to standard output. |
| `star fmt FILE.st --write` | Rewrite the source using canonical formatting. |
| `star fmt FILE.st --check` | Exit nonzero if formatting changes are needed. |
| `star repl` | Start the multiline interactive prompt. Type `exit` or `quit` to leave. |
| `star docs` | Print the generated standard library reference. |
| `star docs --output PATH` | Write the standard library reference to PATH. |
| `star --version` | Print the interpreter version. |
| `star --help` | Show command help. |

`python -m star_language` remains available and supports the same subcommands.

Standard library modules are imported explicitly. They include `math`, `random`, `text`, `json`, `files`, `time`, `collections`, and `console`; `console.ask(prompt?)` reads one line of terminal input. Run `star docs` for function signatures.

Exit codes: 0 means success; 1 means STAR syntax/runtime error, static-analysis error, or formatting mismatch; 2 means command-line, file-access, or invalid execution-limit error.

When Windows reports that `star` is not recognized, add the active Python installation's Scripts folder to the user PATH and open a new terminal. Find the path with `python -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"`.

---

# SOURCE: COMPATIBILITY.md

# STAR Compatibility Policy

STAR uses semantic versioning for the installed interpreter and documents the language version in each release.

- Patch releases fix implementation defects without intentionally changing valid program behavior.
- Minor releases may add syntax, standard-library modules, diagnostics, and CLI commands. Existing valid programs retain their established behavior; new keywords are introduced carefully and documented.
- Major releases may change existing syntax or semantics only with a migration guide and explicit release notes.
- Runtime errors and static-analysis warnings may become more precise without being treated as language changes.
- Standard-library APIs are versioned with the language. Existing names and argument behavior are retained for the duration of a major release.
- Experimental host integration is opt-in and separate from the core language.

The v1.0 compatibility baseline is defined by [LANGUAGE_SPEC.md](LANGUAGE_SPEC.md), [CLI_REFERENCE.md](CLI_REFERENCE.md), and the executable regression suite. Python is an implementation detail; STAR source is not Python source.

---

# SOURCE: docs/BUILDING.md

# Building and exporting

## Engine executable

```powershell
python -m pip install -e ".[engine-build]"
python -m PyInstaller --noconfirm --clean star-engine.spec
```

## Project export

```powershell
star-engine build MyGame --output dist
```

The export command validates the project, generates a scoped launcher/spec and
runs PyInstaller.

## Export collection rules

The current `ProjectService.build` recursively collects every regular file
inside the project except:

- `.git`, `.hg`, `.svn`, `.venv`, `venv`, `__pycache__`, `build`, `dist`,
  `tests` and `test` directories.
- `.env`, `.env.local`, `.env.development`, `.env.production`,
  `credentials.json`, `secrets.json`, `id_rsa`, `id_ed25519`.
- `.pem`, `.key`, `.p12`, `.pfx` private-key suffixes.
- Symlinks.
- Generated `_star_export_launcher.py` and `_star_export.spec`.

Imported STAR modules and project assets are included only if they are regular
files below the project root. Files outside the project root and symlinks are
excluded. The generated launcher uses the PyInstaller extraction directory as
the runtime project root, preserving project-relative paths.

## Clean

```powershell
star-engine clean MyGame
```

`clean` removes `build`, `dist`, `_star_export_launcher.py` and
`_star_export.spec`. It does not remove saved-game data or source project files.

## Verification

```powershell
star-engine check MyGame
star-engine build MyGame --output dist
.\dist\MyGame.exe
```

Verify on Windows with the SDL dummy driver for automated smoke:

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
.\dist\MyGame.exe
```

The project executable is not considered release-verifiable on a clean Windows
machine until it is tested there with real Pygame audio/video, asset loading,
save files and STAR/Python entry scripts.

---

# SOURCE: docs/cli.md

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

---

# SOURCE: docs/DOCUMENTATION_AUDIT.md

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

---

# SOURCE: docs/engine/index.md

# STAR Engine

STAR Engine is an optional Pygame CE/Pymunk 2D runtime. It preserves a clear
separation between scenes, objects, components, input, assets, rendering,
physics and audio.

## Run a script

```powershell
star-engine run MyGame
star-engine run examples\star_adventure\main.st
```

## Public package

Import engine types through `star_engine` or their implementation modules.
The API includes scenes, game objects, transforms, components, sprites,
cameras, animation, particles, physics, audio and profiling.

See the existing graphics, physics, input/assets, particles and audio guides
listed in `docs/STAR_ENGINE_ROADMAP.md`.

## Engine and settings

```python
from star_engine import Engine, EngineSettings

settings = EngineSettings(
    width=800,
    height=600,
    title="My Game",
    target_fps=60,
)
with Engine(settings, project_root="MyGame") as engine:
    engine.run(max_frames=600)
```

`Engine(...)` creates a Pygame window, renderer, scene manager, input manager,
asset manager, audio manager and scripting manager. Constructor parameters are
`settings=None`, `project_root=None`, `asset_directory="assets"`,
`script_max_steps=10000`, and `profiling=False`. Closed engines cannot run
again. `run(update=None, draw=None, on_event=None, *, max_frames=None)` returns
after window close or `max_frames`.

## Scenes and objects

`SceneManager.create_scene(name)`, `get_scene(name)`, `load_scene(scene)`,
`unload_scene(scene)`, `remove_scene(scene)`, `update(delta_time)` and
`render(renderer)` are implemented.

`Scene.create_object(name=None, *, active=True, parent=None, layer="default",
draw_priority=0)` creates a uniquely identified object. `get_object(identifier)`
accepts name or UUID. `find_objects(name)`, `destroy_object(obj,
recursive=False)`, `update(delta_time)` and `render(renderer)` are implemented.

`GameObject` exposes immutable `id`, mutable `name`, `active`,
`active_in_hierarchy`, `layer`, `draw_priority`, `destroyed`, `parent`,
`children`, `components`, `transform`, and `scene`.
Use `add_component`, `get_component`, `get_components`, `remove_component`,
`set_parent(parent, keep_world=True)`, `destroy(recursive=False)`.

## Transform and components

`Transform` exposes local/world `position`, `rotation`, `scale`, with
`translate`, `set_world_position`, `rotate`, `set_world_rotation`,
`set_world_scale`, `transform_point`, `inverse_transform_point`,
`look_at` and hierarchy-related properties where supported.

`Component` lifecycle is `on_create`, `on_start`, `on_update`,
`on_render`, `on_scene_load`, `on_scene_unload`, and `on_destroy`.
Components expose `enabled`, `game_object`, `started` and destroyed state.

## Rendering

`Renderer(surface)` provides `clear`, `draw_image`, `draw_sprite`, `draw_rect`,
`draw_outline_rect`, `draw_circle`, `draw_ellipse`, `draw_line`,
`draw_polygon`, `draw_particles`, `world(camera)`, `screen_space(camera?)`,
and `opacity(factor)`. Screen coordinate methods reject out-of-range values.

`Camera2D(position=(0,0), *, zoom=1.0, rotation=0.0, viewport=None,
boundaries=None, follow_smoothing=0.0)` provides `position`, `zoom`,
`rotation`, `viewport`, `boundaries`, `follow_smoothing`, `follow_target`,
`move`, `follow`, `update`, `world_to_screen`, `screen_to_world`,
`viewport_rect`, and `is_point_visible`.

`SpriteComponent(assets, image_path, *, visible=True, flip_x=False,
flip_y=False, alpha=255, tint=None, origin=(0.5,0.5), anchor=(0.5,0.5),
scale=(1,1), rotation=0.0, depth=0.0, opacity=1.0)` exposes `image`,
`visible`, flipping, alpha, tint, origin, anchor, scale, rotation, depth,
opacity, `fade_to`, and `world_bounds`.

`SpriteSheet(asset_manager, image_path, frame_width, frame_height)` extracts
and caches frames; `AnimationClip(name, frame_indices, frame_duration=0.1,
loop=True)`, `AnimationPlayer(sheet)`, and `AnimationComponent(player)`
provide delta-time playback. Player controls include `add_clip`, `play`,
`pause`, `resume`, `stop`, `reset`, `update`, and state properties.

`RenderLayer(identifier, order, *, visible=True, enabled=True, opacity=1.0)`
provides stable active sorting and per-layer opacity.

## Input and assets

`InputManager` exposes keyboard held/pressed/released queries, mouse position,
button and wheel state, actions, listeners and `process_event`.
`AssetManager(project_root, *, asset_directory="assets")` resolves only
project-relative asset paths, caches Pygame surfaces, and provides
`load_image`, `resolve_asset_path`, `unload`, `unload_all` and cache counts.

## Particles

`ParticleConfig(...)` validates emission and transition configuration.
`ParticleEmitter(config, *, position=(0,0), seed=None, system=None)` provides
`start`, `stop`, `pause`, `resume`, `burst`, `destroy` and counts.
`ParticleSystem(*, max_particles=5000, max_delta_time=0.1)` owns emitters,
clears particles, updates and renders all particles and provides
`add_emitter`, `burst`, `clear`, `particle_count`, `emitters` and `particles`.

## Physics

`PhysicsWorld(scene, ...)` manages fixed-step Pymunk simulation, gravity,
bounds, fixed-step stepping, body registration, collision subscriptions,
query APIs and cleanup. `RigidBody2D(body_type=dynamic, *, mass=None,
velocity=(0,0), angular_velocity=0, gravity_scale=1, damping=0,
angular_damping=0, fixed_rotation=False, collision_filter=None)` provides
position/velocity/rotation properties and force/impulse controls.

Colliders: `BoxCollider(size, *, sensor=False, density=1.0, friction=0.5,
restitution=0.0, collision_filter=None)`, `CircleCollider(radius, ...)`,
`PolygonCollider(points, ...)`, `SegmentCollider(start, end, ...)`.
`CollisionFilter(categories=..., mask=..., group=0)`,
`PhysicsHit` and `CollisionEvent` are the validated query/event values.

## Audio

`AudioManager(asset_manager, settings=None)` initializes/shuts down the Pygame
mixer and owns cached sounds and streaming music. `Sound`,
`Music`, `AudioChannel`, `AudioGroup`, `AudioSource`, and `AudioListener`
provide playback, volume, fade, priority/group and positional controls.
Audio methods raise `AudioError` for mixer/device/resource failures.

## Profiling

`EngineProfiler(enabled=False, spike_threshold_ms=20.0)` is opt-in. It provides
`begin_frame`, `end_frame`, `measure(name)`, `statistics`,
`memory_snapshot`, `start_tracing`, `stop_tracing` and `reset`.
`Engine(..., profiling=True)` attaches the profiler.

---

# SOURCE: docs/index.md

# STAR Technologies v1.0

Build games and applications with the English-like [STAR Language](language/index.md),
the 2D [STAR Engine](engine/index.md), or the graphical [STAR Studio](studio/index.md).

## Quick start

```powershell
python -m pip install -e ".[engine,studio]"
star-engine create MyGame
star-engine run MyGame
star-studio MyGame
```

Create and run a STAR program:

```star
remember name as "STAR"
show "Hello, " + name
```

---

# SOURCE: docs/language/index.md

# STAR Language

STAR is case-sensitive for identifiers and case-insensitive for keywords and
comparison phrases. One statement is normally written per line. Comments begin
with `#`.

## First program

```star
show "Hello, STAR!"
```

Run it with:

```powershell
star hello.st
```

## Variables

```star
remember score as 0
remember name as "Alex"
remember alive as true
set score to 100
change score by 10
```

## Data types

STAR supports integers, finite floating-point numbers, strings, booleans,
`null`, lists and dictionaries.

## Expressions

```star
remember total as 10 + 20
remember result as 100 / 5
remember doubled as (5 + 5) * 2
```

Operators include `+`, `-`, `*`, `/`, `%`, unary signs and parentheses.

## Conditions

```star
if score is greater than 50
show "Passed"
otherwise
show "Try again"
end
```

Supported comparisons are `is equal to`, `is not equal to`, `is greater than`,
`is less than`, `is greater than or equal to` and `is less than or equal to`.
Logical operators are `AND`, `OR` and `NOT`.

## Loops

```star
repeat (3) times
show "Again"
end

repeat while score is less than 100
change score by 10
end

repeat until score is equal to 100
change score by 10
end
```

## Actions

```star
create action greet(name)
show "Hello, " + name
end

do greet("Alex")

create action square(value)
return value * value
end

remember answer as square(12)
```

Actions may have parameters and return values. Execution is bounded by the
interpreter step limit.

## Collections

```star
remember inventory as ["sword", "shield"]
remember player as {name: "Alex", health: 100}
change inventory at 0 to "bow"
change player.health to 90
add "map" to inventory

repeat for each item in inventory
show item
end
```

---

# SOURCE: docs/language/stdlib.md

# Standard library

Import modules explicitly:

```star
use math as m
use text as t
use random as r
use json as j
use files as f
use time as tm
use collections as c
use console as console
```

## Return and error rules

All standard-library calls validate argument counts and types at the source
call location. Invalid values raise a source-located STAR runtime error.
The examples below assume an active interpreter and avoid random/time-dependent
output except where behaviour is explicitly nondeterministic.

## math

| Name | Signature | Required | Optional | Accepted types | Returns |
|---|---|---|---|---|---|
| `math.abs` | `abs(number)` | number | — | integer or float | same numeric family |
| `math.round` | `round(number, places?)` | number | integer places, default 0 | integer/float and integer | integer or float |
| `math.floor` | `floor(number)` | number | — | integer/finite float | integer |
| `math.ceiling` | `ceiling(number)` | number | — | integer/finite float | integer |
| `math.square` | `square(number)` | number | — | integer/finite float | number |
| `math.min` | `min(number, ...)` | at least one number | additional numbers | integers/floats | number |
| `math.max` | `max(number, ...)` | at least one number | additional numbers | integers/floats | number |

```star
use math as math
show math.abs(-12)
show math.round(3.14159, 2)
show math.floor(3.9)
show math.ceiling(3.1)
show math.square(9)
show math.min(4, 2, 8)
show math.max(4, 2, 8)
```

Output: `12`, `3.14`, `3`, `4`, `81`, `2`, `8`.

## random

| Name | Signature | Required | Returns | Notes |
|---|---|---|---|---|
| `random.integer` | `integer(low, high)` | two integers | integer | Bounds are inclusive |
| `random.decimal` | `decimal()` | none | float | From 0 inclusive to less than 1 |
| `random.choice` | `choice(list)` | non-empty list | matching STAR value | The input is not modified |
| `random.shuffle` | `shuffle(list)` | list | list | Returns a shuffled copy |

```star
use random as random
show random.choice(["rock", "paper", "scissors"])
show random.integer(1, 6)
show random.shuffle([1, 2, 3])
```

Exact random values are nondeterministic. `low` must not exceed `high`;
`choice` rejects an empty list.

## text

| Name | Signature | Accepted | Returns |
|---|---|---|---|
| `text.length` | `length(value)` | string, list or dictionary | integer |
| `text.uppercase` | `uppercase(text)` | string | string |
| `text.lowercase` | `lowercase(text)` | string | string |
| `text.contains` | `contains(container, value)` | string/list/dictionary plus compatible value | boolean |
| `text.replace` | `replace(text, old, new)` | three strings | string |
| `text.split` | `split(text, separator)` | two strings; separator non-empty | list |
| `text.join` | `join(separator, list)` | string and list of strings | string |

```star
use text as text
show text.length("STAR")
show text.uppercase("hello")
show text.lowercase("STAR")
show text.contains("Hello", "ell")
show text.replace("banana", "a", "o")
show text.split("a,b,c", ",")
show text.join("-", ["red", "green"])
```

## json

| Name | Signature | Accepted | Returns |
|---|---|---|---|
| `json.parse` | `parse(text)` | JSON text string | STAR value |
| `json.encode` | `encode(value)` | JSON-compatible STAR value | compact UTF-8 JSON text |

```star
use json as json
remember data as json.parse("{\"name\":\"Alex\",\"health\":100}")
show data.name
show json.encode(["map", 2, true, null])
```

`json.parse` rejects non-finite JSON constants and reports line/column.
`json.encode` rejects unsupported values, circular lists/dictionaries and
values that cannot be represented by JSON.

## files

All file functions use paths relative to the entry STAR program directory.
Absolute paths and escaping paths are rejected. Secret/metadata names and
private-key suffixes are blocked. Reads and writes are limited to 10 MiB.

| Name | Signature | Returns |
|---|---|---|
| `files.exists` | `exists(path)` | boolean |
| `files.read` | `read(path)` | UTF-8 string |
| `files.write` | `write(path, text)` | `null` |
| `files.create_folder` | `create_folder(path)` | `null` |
| `files.list` | `list(path)` | sorted list of visible names |

```star
use files as files
do files.create_folder("save")
do files.write("save/player.txt", "Alex")
show files.read("save/player.txt")
show files.exists("save/player.txt")
show files.list("save")
```

The write example creates a project-relative `save/player.txt` file.
`files.list` filters blocked secret/metadata names and private-key suffixes.

## time

| Name | Signature | Returns |
|---|---|---|
| `time.current_time` | `current_time()` | local `HH:MM:SS` text |
| `time.date` | `date()` | local `YYYY-MM-DD` text |
| `time.wait` | `wait(seconds)` | `null` |

`time.wait` accepts 0 through 60 seconds and rejects negative or larger values.

```star
use time as time
show time.date()
show time.current_time()
do time.wait(0.01)
```

## collections

| Name | Signature | Returns |
|---|---|---|
| `collections.sort` | `sort(list)` | sorted copy |
| `collections.find` | `find(list, value)` | first zero-based index or `-1` |
| `collections.contains` | `contains(list, value)` | boolean |
| `collections.first` | `first(list)` | first item |
| `collections.last` | `last(list)` | last item |

`collections.sort` requires a list containing only integers/floats or only
strings, and homogeneous items at the same level. Empty lists are allowed.
`first` and `last` reject empty lists.

```star
use collections as collections
show collections.sort([3, 1, 2])
show collections.find(["a", "b", "a"], "a")
show collections.contains(["a", "b"], "b")
show collections.first([10, 20])
show collections.last([10, 20])
```

## console

| Name | Signature | Returns |
|---|---|---|
| `console.ask` | `ask(prompt?)` | one line of terminal input as text |

```star
use console as console
remember name as console.ask("Name: ")
show "Hello, " + name
```

## math

- `abs(value)` — absolute number.
- `round(value, digits?)` — rounded number.
- `floor(value)` — greatest integer not greater than value.
- `ceiling(value)` — least integer not less than value.
- `square(value)` — value multiplied by itself.
- `min(...values)` — smallest numeric value.
- `max(...values)` — largest numeric value.

## random

- `integer(low, high)` — inclusive integer.
- `decimal()` — random decimal from 0 inclusive to 1 exclusive.
- `choice(list)` — random item.
- `shuffle(list)` — shuffled copy.

## text

- `length(value)` — string/list/dictionary length.
- `uppercase(value)`, `lowercase(value)`.
- `contains(container, item)`.
- `replace(value, old, new)`.
- `split(value, separator)`.
- `join(separator, values)`.

## json

Inspect `star_language/stdlib.py` for exported behavior, or run `star docs`.

---

# SOURCE: docs/LAUNCH_READINESS.md

# Launch readiness

See the repository `LAUNCH_READINESS.md` for the audited baseline, missing work,
risks and implementation sequence.

---

# SOURCE: docs/performance/BASELINE.md

# STAR Engine V0.9a Baseline

## Baseline status

V0.8 project creation/export systems are not present in the inspected project.
This baseline therefore measures the current V0.7.0 implementation; V0.9
development continues without claiming V0.8 functionality. The actual code
package now reports engine version 0.9.0 while completing staged
optimisations.

## Environment

- Windows 11
- AMD64
- Python 3.14.7
- Pygame CE 2.5.8
- Pymunk 7.4.0
- Resolution: 800x600
- Target FPS: 60
- Headless SDL dummy video driver

## Object-update baseline

This scenario updates a scene containing only empty game objects and clears a
surface. It excludes Pygame display flipping and is suitable as an object/update
baseline, not as a complete graphical benchmark.

| Objects | Average | Median | P95 | P99 | Worst | Repetitions |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.116 ms | 0.104 ms | 0.147 ms | 0.147 ms | 0.147 ms | 5 |
| 500 | 0.330 ms | 0.330 ms | 0.331 ms | 0.331 ms | 0.331 ms | 5 |
| 1,000 | 0.551 ms | 0.544 ms | 0.577 ms | 0.577 ms | 0.577 ms | 5 |

The values vary with system scheduling and are not guaranteed FPS targets.
Run `python examples/engine/performance_benchmark.py` to repeat the baseline.

Machine-readable output is saved to [BASELINE.json](BASELINE.json).

## Post-optimisation repeat

The same benchmark was repeated after adding bounded transformed-sprite
caching, camera culling, component lookup caches and particle reuse:

| Objects | Average | Median | P95 | P99 | Worst |
|---:|---:|---:|---:|---:|---:|
| 100 | 0.104 ms | 0.103 ms | 0.106 ms | 0.106 ms | 0.106 ms |
| 500 | 0.338 ms | 0.338 ms | 0.339 ms | 0.339 ms | 0.339 ms |
| 1,000 | 0.618 ms | 0.615 ms | 0.632 ms | 0.632 ms | 0.632 ms |

The 100-object result improved, while the 500/1,000-object repeats are
measurement-noise or scheduling-limited comparisons rather than a claimed
improvement. The baseline operation has little work, so component/render caches
do not necessarily improve synthetic empty-object updates.

## Instrumentation

The opt-in `EngineProfiler` reports frame FPS/percentiles, named section times,
and memory/resource counts. It is disabled by default. Pass
`profiling=True` to `Engine(...)` to enable it.

---

# SOURCE: docs/projects.md

# Projects

A project contains `star_project.json`, an entry script, `assets/`, `scripts/`
and `scenes/`.

```powershell
star-engine create MyGame
star-engine run MyGame
star-engine check MyGame
star-engine build MyGame --output dist
```

The CLI and Studio use the same `GameProject` and `ProjectService` classes.

---

# SOURCE: docs/scripting/python.md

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

---

# SOURCE: docs/scripting/star.md

# STAR scripting

Attach a STAR script to a game object with `ScriptComponent`, or use
`game.add_script(handle, "scripts/example.st")`.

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

---

# SOURCE: docs/STAR_ENGINE_AUDIO.md

# STAR Engine Audio

STAR Engine V0.6 provides optional Pygame CE mixer audio. It uses no new
runtime dependency: install the existing `engine` extra for Pygame CE. STAR
Language alone remains independent of the engine and audio backend.

```powershell
python -m pip install -e ".[engine]"
```

## Initialization and assets

`Engine` owns `engine.audio` (also available as `engine.audio_manager`). Audio
is lazy by default, so existing engine projects do not open an audio device
unless audio is requested. Call `engine.audio.initialize()` explicitly or set
`AudioSettings(auto_initialize=True)` to require audio during engine startup.
An unavailable device raises `AudioError`; it is not silently treated as a
successful initialization. `Engine.close()` unloads audio resources and shuts
down a mixer initialized by STAR.

```python
from star_engine import AudioSettings, Engine, EngineSettings

with Engine(
    EngineSettings(audio=AudioSettings(auto_initialize=True)),
    project_root="my_game",
    asset_directory="assets",
) as engine:
    sound = engine.audio.load_sound("effects/pickup.wav")
    channel = sound.play()
```

Audio paths are relative to the same configured asset root as images. Absolute
paths, paths that traverse or resolve outside the asset root, missing files,
and unsupported extensions are rejected. Sound effects are decoded through a
closed file handle and cached as mixer resources. `Sound.unload()` and
`AudioManager.unload_all()` release cached effects. Supported common file
extensions are WAV, OGG, MP3 and FLAC, subject to the codecs included in the
active SDL_mixer/Pygame build. Decode and device errors raise `AudioError`.

The default mixer configuration is 44.1 kHz, signed 16-bit stereo, a 512-sample
buffer, and 16 mixer channels. `AudioSettings` can configure these values and
initial master, sound-effect, and music volumes. Volumes are normalized from
0.0 (silent) to 1.0 (full).

## Sound effects, channels and groups

```python
effects = engine.audio.create_group("effects")
pickup = engine.audio.load_sound("effects/pickup.wav")
pickup.group = effects
pickup.volume = 0.8
channel = pickup.play(priority=2, fade_ms=30)

engine.audio.master_volume = 0.75
engine.audio.sound_volume = 0.9
effects.volume = 0.5
effects.mute()
effects.unmute()
```

Repeated `load_sound()` calls for the same resolved path return the same
`Sound`. `play()` returns an `AudioChannel`, or `None` when all channels are
occupied by equal/higher-priority playback. A higher-priority request reuses
the lowest-priority channel; a lower/equal request cannot interrupt it. An
explicit channel can be selected by index or `AudioChannel` handle. Set
`sound.prevent_overlap = True` or pass `prevent_overlap=True` to suppress
duplicate concurrent playback. Channels expose playback state, stop/fadeout,
priority, index, and their STAR `Sound` handle, never the Pygame channel.

Changing master, effects, per-sound, or group volume updates active effect
channels. Groups own shared volume and mute state; separate groups can be used
for UI, ambience, dialogue, and gameplay effects.

## Streaming music and fades

Long tracks use Pygame's streaming music interface; `Music` caches only its
project-confined path/metadata, not a decoded copy of the complete track.

```python
music = engine.audio.load_music("music/ambient.ogg")
music.volume = 0.7
music.play(loops=-1, fade_ms=800)
music.pause()
music.resume()
music.fadeout(1000)

next_track = engine.audio.load_music("music/combat.ogg")
engine.audio.transition_music(next_track, fade_ms=700, fade_in_ms=700)
```

`transition_music()` fades the current stream out, then starts the next with
its own optional fade-in; SDL_mixer's single streaming music slot does not play
two music files simultaneously. `Music.is_playing` and `Music.is_paused` expose
state. `Music.stop()` stops
immediately by default; `Music.stop(fade_ms=...)` fades out and completes when
`AudioManager.update()` runs (automatically from the engine loop). A completed
or stopped track must be inactive before `Music.unload()`.

`AudioManager.master_volume`, `sound_volume`, and `music_volume` independently
control the corresponding buses. A track's own `volume` combines with master
and music bus volume.

## Positional audio and component lifecycle

2D positional audio is optional. Coordinates use the engine's pixel-space
`Vector2`. The listener can be moved directly or attached to a game object:

```python
from star_engine import AudioListener, AudioSource

listener.add_component(AudioListener(engine.audio))
source.add_component(
    AudioSource(
        engine.audio,
        "effects/shot.wav",
        spatial=True,
        max_distance=700,
        priority=4,
    )
)
```

Attenuation decreases linearly to zero at `max_distance`; stereo panning follows
the source's horizontal displacement. `AudioSource` updates the source position
while playing. It supports play-on-start, looping, volume, groups, priority,
explicit stop, and configurable stop-on-object-destroy/scene-unload. A scene
reload restarts sources configured with `play_on_start`.

`spatial_audio(source, listener, max_distance)` returns normalized attenuation
and `(left_gain, right_gain)` for custom spatialization. It is intentionally
separate from ordinary non-positional playback.

## Controlled audio events

Subscribe by event name to receive immutable `AudioEvent` records containing
`kind`, the project-resolved resource path (when applicable), and mixer channel
index (for sound effects):

```python
def on_audio(event):
    print(event.kind, event.resource, event.channel)

engine.audio.subscribe("sound_started", on_audio)
engine.audio.subscribe("sound_finished", on_audio)
engine.audio.subscribe("music_started", on_audio)
engine.audio.unsubscribe("sound_started", on_audio)
```

Events include sound started/finished/stopped and music started/finished/
stopped/paused/resumed. Finish events are polled from the engine loop.
Callbacks run synchronously; callback exceptions propagate to the caller.

## Showcase and included assets

Run the interactive showcase:

```powershell
python examples\engine\audio_showcase.py
```

Controls: `1` and `2` play effects, `3` plays a positional pulse, `T` transitions
music with sequential fades, `F` fades music out/in, `M` mutes all audio, `G`
mutes the effects group, and Up/Down changes master volume. Move the mouse to move the listener. The
included WAV loops and effects were synthesized specifically for the showcase
and are released under CC0 1.0; see
[`examples/engine/audio_assets/LICENSE.txt`](../examples/engine/audio_assets/LICENSE.txt).

For a headless backend diagnostic, use `star-engine audio-check`. Automated
tests set `SDL_AUDIODRIVER=dummy`; no speakers or audio device are required.

---

# SOURCE: docs/STAR_ENGINE_GRAPHICS.md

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

---

# SOURCE: docs/STAR_ENGINE_INPUT_ASSETS.md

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

---

# SOURCE: docs/STAR_ENGINE_PARTICLES.md

# STAR Engine Particle System

V0.4d provides a component-owned 2D particle system. Each `ParticleSystem`
manages particle state in compact records; particles are not individual scene
objects or components.

## Create an emitter

Attach a system to a scene object and add an emitter:

```python
from star_engine import ParticleConfig, ParticleSystem

effects = scene.create_object("Effects")
system = effects.add_component(ParticleSystem(max_particles=3000))
emitter = system.add_emitter(
    ParticleConfig(
        emission_rate=30,
        max_particles=300,
        spawn_area=(12, 8),
        direction=-90,
        direction_variation=20,
        speed=50,
        speed_variation=10,
        acceleration=(0, 15),
        lifetime=1.2,
        lifetime_variation=0.2,
        initial_size=6,
        final_size=1,
        initial_color=(255, 210, 100),
        final_color=(255, 65, 15),
        initial_alpha=240,
        final_alpha=0,
    ),
    position=(0, 0),
    seed=123,
    emitting=True,
)
```

The emitter position is an offset from the host object's world position.
`spawn_area=(width, height)` samples uniformly inside a centered rectangle.
Direction is in degrees, with `-90` pointing up and `90` down in screen
coordinates. Numeric speed, lifetime, and size variation values are symmetric
offsets from their base values; sampled speed and size are clamped at zero,
and lifetime is kept positive. Direction variation is an absolute angle range.
Color variation independently adjusts RGB channels by a random amount up to
the configured integer; alpha is not randomized.

`ParticleConfig` also accepts an optional Pygame `Surface` texture, rotation,
and angular velocity. Textured records share that surface as read-only input;
the renderer copies it before tinting, scaling, or rotating. The final RGBA
color transition and the separate `initial_alpha` / `final_alpha` transition
multiply together.

## Runtime controls and limits

- `emitter.start()`, `stop()`, `pause()`, and `resume()` control continuous
  emission. `stop()` clears fractional emission carry; it does not remove live
  particles.
- `emitter.burst(count)` creates particles immediately and returns the count
  actually emitted.
- `emitter.destroy(clear_particles=False)` unregisters it. Pass `True` to
  remove its remaining particles too.
- `system.burst(config, count, seed=None)` is a one-shot convenience.
- `system.clear()` removes active particles and releases per-emitter capacity.
- `system.particle_count`, `system.particles`, `system.emitters`, and
  `emitter.particle_count` provide read access to current state.
- `ParticleConfig.max_particles` limits one emitter; `ParticleSystem`'s
  `max_particles` is the shared ceiling across all emitters.
- The system limits a single simulation/emission update to
  `max_delta_time` (default 0.1 seconds), preventing a stalled frame from
  causing large motion or emission jumps. Set this when constructing the
  component if a different catch-up cap is appropriate.

Motion and property transitions use engine delta time. Constant acceleration
uses the elapsed-time kinematic update, and emission preserves fractional
particle counts between frames. Supplying an emitter seed makes its random
variation reproducible.

The system renders as part of its host object's scene layer. Particles use the
same world-to-screen camera transform, viewport clip, and layer opacity as the
rest of the scene. The renderer batches into one reusable transparent overlay.

## Effects, showcase, and benchmark

Reusable configurations in `examples/engine/particle_presets.py` demonstrate
dust, rain, snow, sparks, smoke, magic, collectible bursts, and explosions.
Launch the interactive showcase:

```powershell
python examples\engine\particle_showcase.py
```

Keys 1-6 toggle continuous effects; keys 7-8 create collectible and explosion
bursts. Run the headless update benchmark with:

```powershell
python examples\engine\particle_benchmark.py
```

The benchmark does not include rendering and its rate depends on the machine
and Python build. See the repository BUILD_STATUS.md for the recorded
run associated with this release.

---

# SOURCE: docs/STAR_ENGINE_PHYSICS.md

# STAR Engine Physics

STAR Engine physics is an optional engine subsystem. Public APIs expose STAR
types, identifiers, vectors, and immutable result records; the Pymunk `Space`,
`Body`, and `Shape` objects remain private implementation details.

## Installation and backend

Install the engine extra to get Pygame CE and the pinned physics backend:

```powershell
python -m pip install -e ".[engine]"
```

The backend is **Pymunk 7.4.0**, licensed under MIT. Its release supports
Python 3.9+ and provides a native `cp314-win_amd64` wheel. On Python 3.14 it
requires `cffi>=2.0.0` (with `pycparser` as a transitive dependency). This
release was installed and exercised on Windows 11 / Python 3.14.7; a
deterministic 60-step simulation completed successfully. The core STAR
Language package still declares no mandatory runtime dependencies; Pymunk is
only installed through the optional `engine` extra.

## Scene worlds and fixed-step simulation

Each scene owns an independent, lazily created `PhysicsWorld`. Configure it
before loading the scene. Loading registers bodies; unloading removes backend
resources while preserving component definitions for a later reload. Removing
a scene disposes its world. A world is advanced automatically by
`Scene.update()` after scene and game-object update callbacks, so components
can apply forces before the next fixed simulation step.

```python
scene.physics_world.gravity = (0, 900)  # pixels / second squared
scene.physics_world.frequency = 60
scene.physics_world.max_substeps = 8
scene.physics_world.max_frame_time = 0.2
```

The accumulator decouples simulation frequency from render FPS. A frame-time
spike is clamped by `max_frame_time`; if `max_substeps` is reached, excess
whole-step time is dropped and counted in diagnostics rather than causing an
unbounded catch-up spiral. Rendered dynamic transforms interpolate between the
last two fixed-step states. Manual transform edits and rigid-body position or
rotation assignments teleport the backend body and reindex its broadphase
shapes. Physics drives dynamic transforms; non-physics objects retain normal
transform behavior.

Worlds use a configurable pixel scale (default 100 pixels per physics unit).
STAR coordinates use pixels, positive Y downward, and positive rotation
clockwise. Pymunk uses physics units, positive Y upward, and positive rotation
counterclockwise. `PhysicsUnits` centrally converts positions, vectors,
lengths, and angles. Gravity, velocity, force, impulse, and collider geometry
follow that conversion. `RigidBody2D` controls its object's world position and
rotation; collider dimensions are pixel values and do not inherit transform
scale.

## Rigid bodies and colliders

```python
from star_engine import (
    BodyType,
    BoxCollider,
    CircleCollider,
    RigidBody2D,
    SegmentCollider,
)

crate = scene.create_object("Crate")
crate.transform.position = (240, 40)
body = crate.add_component(
    RigidBody2D(BodyType.DYNAMIC, mass=2, gravity_scale=1)
)
crate.add_component(BoxCollider((32, 32), friction=0.7, restitution=0.2))

floor = scene.create_object("Floor")
floor.transform.position = (400, 560)
floor.add_component(RigidBody2D(BodyType.STATIC))
floor.add_component(SegmentCollider((-300, 0), (300, 0), radius=4))
```

`BodyType` supports `STATIC`, `DYNAMIC`, and `KINEMATIC`. Mass is positive for
dynamic bodies. Dynamic bodies respond to gravity and collisions; static
bodies do not move; kinematic bodies move from assigned velocity without
responding to forces. `RigidBody2D.active` removes/restores the body and its
colliders from the simulation; disabling the owning GameObject also suspends
its body. `sleep()` and `wake()` control backend sleeping for dynamics.

`BoxCollider(size)`, `CircleCollider(radius)`, `SegmentCollider(start, end,
radius=0)`, and `PolygonCollider(vertices)` support local offsets and clockwise
rotation. Sizes/radii are positive; segment endpoints must differ; polygons
need at least three distinct convex vertices accepted by the backend.
`friction` is non-negative and `restitution` lies between 0 and 1. Sensors
participate in overlap detection but do not resolve collisions.

Forces act over time; impulses change velocity immediately. Positions passed
as an optional application point are world-space pixels:

```python
body.apply_force((0, -600))
body.apply_impulse((180, -40), point=body.position)
body.apply_torque(2500)
body.apply_angular_impulse(120)
body.velocity = (120, 0)
body.angular_velocity = 90  # clockwise degrees / second
```

Forces and impulses are only valid on dynamic bodies. Gravity scale affects
only dynamic-body gravity. Collider friction and restitution are provided to
the solver as material properties.

## Events, sensors, and filtering

Subscribe using a collision-phase string or `CollisionPhase`; `unsubscribe`
returns whether a subscription was removed. Subscriptions are cleared when a
scene's world is disposed.

```python
from star_engine import CollisionPhase

token = scene.physics_world.subscribe(
    CollisionPhase.TRIGGER_ENTER,
    lambda event: print("entered:", event.object_a_id, event.object_b_id),
)
scene.physics_world.unsubscribe(token)
```

Phases include `collision_begin`, `collision_stay`, `collision_separate`,
`trigger_enter`, `trigger_stay`, and `trigger_exit`. Components can implement
`on_collision_enter(event)`, `on_collision_stay(event)`,
`on_collision_exit(event)`, `on_trigger_enter(event)`,
`on_trigger_stay(event)`, and `on_trigger_exit(event)`. Events include both
object and collider IDs, a STAR-coordinate normal and contact points, sensor
state, and solver impulse information where available. Pymunk callbacks only
collect STAR event data; user callbacks run after a fixed step, when it is safe
to destroy objects or transition scenes. `PhysicsWorld.defer(callable)` queues
an additional world mutation until that safe point.

`CollisionFilter(categories=..., mask=..., group=...)` uses 32-bit category
and mask bitfields. A pair interacts only when both masks accept the opposing
category. A shared, non-zero group suppresses collisions between that group;
different groups use the category/mask rule.

## Queries and diagnostics

Queries return immutable `PhysicsHit` values containing object ID, collider
ID, point, normal, distance, and ray fraction—not backend references:

```python
world = scene.physics_world
nearest_hits = world.query_point((100, 100), max_distance=8)
ray_hits = world.raycast((0, 0), (400, 300))
area_hits = world.query_aabb((20, 20, 100, 60))
circle_overlaps = world.overlap_circle((100, 100), 24)
box_overlaps = world.overlap_box((100, 100), (80, 40), rotation=15)
```

`world.diagnostics` reports active and sleeping bodies, substeps in the most
recent update, physics-update seconds, gravity, accumulator, and dropped time.
It measures the simulation/update work, not scene rendering or display
presentation.

## Debug rendering and demos

Call `world.debug_render(renderer, enabled=True)` from a scene render callback
or use `PhysicsDebugRenderer(world, enabled=True)`. It draws collider outlines,
sensor regions, body centers, latest contact points/normals, and configured
world bounds. Rendering respects the active renderer camera and does not
change its clip/camera state.

Run the interactive playground:

```powershell
python examples\engine\physics_playground.py
```

Use `1` / left-click for boxes, `2` / right-click for circles, `X` to remove a
spawned object, `G` to toggle physics debug rendering, `P` to pause/resume,
Space to apply an impulse to spawned bodies, and Up/Down to adjust gravity.
The playground includes static platforms with different materials, a sloped
segment, a moving kinematic platform, sensors, collision/trigger events,
spawning and removal.

Run the repeatable 100 / 500 / 1,000 body benchmark, including crowded
collisions, with:

```powershell
python examples\engine\physics_benchmark.py
```

It reports CPU/system, Python, Pygame CE, Pymunk versions and average, median,
and worst per-frame physics-only, headless-scene-render, and combined
update/render times. Results depend on hardware and should not be compared
without matching scenarios and settings.

---

# SOURCE: docs/STAR_ENGINE_ROADMAP.md

# STAR Engine Architecture and Roadmap

## Architecture

STAR Engine is a separate `star_engine` Python package alongside `star_language`. The engine does not fork or modify the STAR interpreter.

The V0.1 foundation provides:

- `EngineSettings`: validated window size, caption, target frame rate, and background color.
- `Engine`: owns the Pygame CE window and lifecycle; calls update, draw, and event callbacks.
- `Renderer`: exposes only basic clear, rectangle, circle, and line drawing.
- `EngineEvent`: reports normalized quit events while retaining the backend event for Python examples.

V0.2 adds `SceneManager`, `Scene`, `GameObject`, `Transform`, and `Component`. Each engine owns a scene manager that updates and renders only its active scene. A scene switch unloads the old scene before loading the new one; reentrant switches from scene lifecycle hooks are rejected. Unloading preserves objects, while removing a scene destroys its objects.

Game objects have immutable unique IDs and names, a built-in transform, activation state, and an ordered component list. Names are unique within each scene; unnamed objects receive the next available `GameObject`, `GameObject (2)`, etc. Components receive `on_create` when attached, `on_start` once when first active in a loaded scene, `on_update` while active, and `on_destroy` when removed or destroyed. Deactivation and scene unloading pause updates but do not destroy components.

Transforms use immutable `Vector2` values and degrees for rotation. Local position, rotation, and scale compose through the parent hierarchy; parenting preserves world transforms by default. Destroying a parent detaches children and preserves their world transforms unless `recursive=True` is explicitly supplied. Circular and cross-scene hierarchies are rejected.

The bridge to STAR Language is intentionally not part of V0.2. The existing `star_language.host.HostAPI` registers typed native actions, copies values at the boundary, validates STAR-compatible return values, and converts host failures to source-located runtime errors. Future engine scripting should expose constrained IDs and primitive values through that API—not Python object references or another interpreter.

Engine tests use SDL's dummy video driver. `python examples/engine/scenes.py` demonstrates scene creation, transforms, components, and scene rendering.

V0.3 adds `InputManager` for event-driven keyboard and mouse state, configurable key actions, normalized input listeners, frame edges/deltas, and focus-loss release handling. `Engine` owns the manager and applies each event once before calling the existing V0.1 `on_event` callback. `AssetManager` confines relative image paths to a configured project asset directory, caches Pygame surfaces, supports unloading, and reports missing/invalid files as `AssetError`. `Renderer.draw_image` blits loaded surfaces. The API and interactive example are documented in [STAR_ENGINE_INPUT_ASSETS.md](STAR_ENGINE_INPUT_ASSETS.md); run `python examples/engine/input_assets_demo.py` for WASD movement and mouse click interaction.

Pygame CE is an optional dependency so installing STAR Language alone remains lightweight. Engine users install the engine extra:

```powershell
python -m pip install -e ".[engine]"
```

V0.4a adds `SpriteComponent`, which loads through the existing `AssetManager`,
and `Camera2D`, which is assigned to a scene. Scene rendering transforms
world-space sprites and primitives consistently; viewport clipping and an
explicit screen-space renderer context are provided. See
[STAR_ENGINE_GRAPHICS.md](STAR_ENGINE_GRAPHICS.md) for the public API and
`python examples/engine/sprite_camera_demo.py` for the integrated demo.

V0.4b adds cached sprite-sheet frame views, immutable animation clips,
delta-time `AnimationPlayer` controls, and `AnimationComponent` integration
with the existing sprite renderer. See the graphics guide and
`python examples/engine/animation_demo.py` for idle/walk/run playback.

V0.4c adds stable scene render layers, per-layer and per-sprite opacity,
delta-time sprite fades, reusable repeating parallax backgrounds, translucent
primitive drawing, and a font-cached text renderer. See the graphics guide
and `python examples/engine/render_layers_demo.py` for an integrated scene.

V0.4d adds component-owned particle emitters with deterministic variation,
delta-time motion and transitions, bounded emission, optional surface textures,
and batched camera-aware rendering. Preset effects and a keyboard-controlled
showcase are in `examples/engine/particle_presets.py` and
`python examples/engine/particle_showcase.py`; see the graphics guide for the
public API and benchmark command.

V0.5 uses optional Pymunk 7.4.0 behind STAR Engine-owned body, collider, event,
query, debug, and diagnostics APIs. Each scene owns a fixed-step physics world.
See [STAR_ENGINE_PHYSICS.md](STAR_ENGINE_PHYSICS.md) and run
`python examples/engine/physics_playground.py` for the integrated playground.

V0.6 adds a lazy, project-path-confined Pygame CE audio manager, cached sound
effects, streaming music, volume and fade controls, priority mixer channels,
groups, 2D attenuation/panning, source/listener components, audio callbacks,
and an interactive showcase. See [STAR_ENGINE_AUDIO.md](STAR_ENGINE_AUDIO.md)
and `python examples/engine/audio_showcase.py`.

V0.7 adds controlled STAR Language integration through isolated interpreter
instances and the existing HostAPI. Script components provide lifecycle
callbacks, fixed-update/collision callbacks, opaque object/resource handles,
project confinement, execution/source limits, source-located errors and
engine subsystem bindings. The `star-engine run <main.st>` command launches a
script entry scene; [STAR_ENGINE_SCRIPTING.md](STAR_ENGINE_SCRIPTING.md)
documents the API and `examples/star_adventure` is the collectible showcase.

V0.9a provides opt-in frame profiling, frame percentiles, memory/resource
snapshots and repeatable benchmark infrastructure. The implementation measured
before renderer/script/particle changes is documented in
[docs/performance/BASELINE.md](performance/BASELINE.md).
V0.9b adds bounded transformed-sprite caching and camera-viewport sprite
culling. V0.9c adds component lookup caching and particle-object reuse.

## Milestones

| Version | Scope | Status |
|---|---|---|
| V0.1 | Window, settings, game loop, delta time, quit events, primitive rendering, logging, moving-shape demo, headless tests | Complete |
| V0.2 | Scenes, game objects, transforms, components, object lifecycle | Complete |
| V0.3 | Keyboard/mouse input and safe, cached assets | Complete |
| V0.4a | Sprite rendering, scene cameras, viewport transforms and clipping | Complete |
| V0.4b | Sprite sheets, time-based animation clips and sprite component integration | Complete |
| V0.4c | Render layers, transparency, parallax and 2D drawing | Complete |
| V0.4d | Particle effects, emitter lifecycle, bounded updates and batched rendering | Complete |
| V0.5a | Scene worlds, rigid bodies, colliders and coordinate conversions | Complete |
| V0.5b | Fixed-step simulation, forces, collision resolution and transform sync | Complete |
| V0.5c | Collision/trigger events, filtering, queries and safe callback lifecycle | Complete |
| V0.5d | Debug rendering, playground, stability and performance measurements | Complete |
| V0.6a | Audio manager, mixer settings, cached sounds, safe asset loading | Complete |
| V0.6b | Streaming music, playback states, volume buses, fades and transitions | Complete |
| V0.6c | Prioritized channels, groups, positional audio, events and lifecycle | Complete |
| V0.6d | Original-asset showcase, stability tests and standalone backend packaging | Complete |
| V0.7 | Controlled STAR interpreter bridge and engine modules | Complete |
| V0.8 | Project configuration, validation, build and Windows export | Complete |
| V0.9 | Profiling, performance, memory/resource stability and diagnostics | Complete |
| V1.0 | Stable release, STAR/Python scripting, Studio, documentation, project/export workflows | Implemented; final verification in progress |

Each milestone is implemented and verified separately. V0.7 scripting, V0.8 project/export, V0.9 profiling and the V1.0 release baseline are all part of v1.0.

---

# SOURCE: docs/STAR_ENGINE_SCRIPTING.md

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

---

# SOURCE: docs/studio/index.md

# STAR Studio

STAR Studio is the graphical editor for STAR Technologies v1.1. It edits the
actual project scene model and plays it back in-process with the real STAR
Engine.

## Install and start

```powershell
python -m pip install -e ".[studio]"
star-studio
star-studio MyGame
```

## Welcome screen

When no project is open, STAR Studio displays a welcome workspace with:

- **New Project** — Create a new STAR project (name, location, scripting language).
- **Open Project** — Open an existing project directory.
- **Recent Projects** — Previously opened projects, stored via Qt `QSettings`.
  Missing or moved directories are removed when selected.

After opening or creating a project, the editor workspace loads automatically.

The welcome screen stays uncluttered until a project is open. The editor then
uses a compact native desktop layout:

- **Scene Tree** on the left, with add and delete controls.
- **2D Scene** as the main workspace tab, with the largest share of the window.
- **Star Script** as a separate workspace tab, with beginner-friendly code starters.
- **Inspector** on the right, with object, transform, and component settings.
- **Assets**, **Output**, **Problems**, and **Profiler** grouped into one bottom dock.

Assets are shown in one project browser rather than duplicated in multiple
lists. Use **View > Project and Output Panel** to hide or restore the bottom dock.
Python remains an optional advanced scripting backend; the Studio interface and
its desktop controls are implemented in Python with PySide6.

The default language is STAR, described in simple English. The Python choice is
labelled **Advanced** and is intended for programmers who already know Python.

## Beginner workflow

For a first game:

1. Choose **Make a New Game**.
2. Enter a game name and save folder.
3. Keep **STAR (Recommended)** selected.
4. Open the game and use the STAR code buttons:
   **Make a character**, **Move with arrow keys**, **Collect a star**, or **Say hello**.
5. Choose **Game > Play** to test the project.

This workflow avoids requiring users to understand scene managers, components,
gizmos or Python before making their first moving game.

### Welcome example projects

The welcome screen lists the real STAR Adventure and STAR Blackjack examples
when those project directories are present in the repository.

## Project creation

Use **File > New Project** (`Ctrl+N`) or the welcome screen to create a project.
Choose:

- Project name
- Project location
- Scripting language (`star` or `python`)

The created project includes `star_project.json`, `assets/`, `scripts/`, an entry
scene, and an entry script.

## Main menu

**File**
- New Project (`Ctrl+N`) — Create a new STAR project.
- Open Project (`Ctrl+O`) — Open an existing project.
- Close Project — Close the current project and return to the welcome screen.
- Save Scene (`Ctrl+S`) — Save the active scene.
- Quit — Exit STAR Studio.

**Edit**
- Undo (`Ctrl+Z`) — Undo the last scene change.
- Redo (`Ctrl+Y`) — Redo the last undone change.

**Scene**
- Create Object — Add a new game object to the scene.
- Delete Selected Object (`Delete`) — Remove the selected game object.

**Game**
- Play (`F5`) — Start project playback.
- Pause (`F6`) — Pause project playback.
- Resume (`R`) — Resume paused playback.
- Stop (`Shift+F5`) — Stop project playback.
- Restart — Stop and restart playback.

**View**
- Reset Workspace — Restore default dock layout.
- Project and Output Panel — Show or hide the bottom dock.

**Help**
- Documentation — Open STAR Studio documentation.
- About STAR Technologies — Show version information.

## Main toolbar

The toolbar provides one-click access to:

- Save, Undo, Redo
- Select tool (`V`), Move tool (`W`), Rotate tool (`E`), Scale tool (`R`)
- Play, Pause, Resume, Stop

Toolbar buttons reflect the actual runtime state. For example, Play is enabled
only when stopped; Pause is enabled only while running.

## Editor workspace

The default editor layout has four areas:

1. **Left** — Scene Tree.
2. **Centre** — 2D Scene and Star Script tabs; the scene view receives the full
   central workspace when selected.
3. **Right** — Inspector for the selected object.
4. **Bottom** — Tabbed Assets, Output, Problems, and Profiler panels.

The welcome screen hides editor docks until a project is opened. Panels can be
resized, floated, and moved. Workspace layout is saved and restored via
`QSettings`; **View > Reset Workspace** returns to the default arrangement.

## Viewport

The viewport renders the live scene model through the real STAR Engine
renderer on an off-screen Pygame surface. It includes:

- World grid with major and minor lines
- X and Y axis indicators at the world origin
- Object selection with golden highlight
- Move/rotate/scale gizmos
- Camera pan (drag empty space) and zoom (scroll wheel)

Click an object to select it. Selection synchronizes between the Scene Tree,
viewport, and Inspector.

## Scene tree

Displays the scene's object hierarchy with:

- Object icons based on type
- Active/inactive indicators (dimmed for inactive)
- Expand/collapse controls
- Search/filter field
- Context menu (create, rename, delete)
- Drag-and-drop reparenting

Double-click an object to rename it. All changes mutate the actual SceneModel
and are undoable.

## Inspector

Displays editable properties for the selected object in collapsible sections:

**Object** — Name, Active, Layer, Draw Priority.
**Transform** — Position X/Y, Rotation, Scale X/Y (with spin boxes).
**Components** — List of attached components with Add/Remove actions.

Numeric properties use spin boxes with appropriate ranges. Changes are applied
immediately to the scene model and participate in undo/redo.

## Bottom workspace

Tabbed panels for runtime diagnostics:

**Output** — Runtime messages, warnings, and errors with severity coloring.
**Debugger** — Runtime error information with source locations.
   (Breakpoints and variable inspection are not implemented.)
**Profiler** — Live EngineProfiler measurements: frame time, FPS, P95 frame
time, parse time, and callback count.

## Playback

Playback runs a headless copy of the project scene in-process. Editor state
and runtime state are kept separate. Runtime errors are captured and shown in
Output and Debugger with source locations.

## Empty states

Every major panel has a purposeful empty state:

- **No project** — Welcome screen with New/Open/Recent actions.
- **No objects** — Guidance on creating the first object.
- **No selection** — Explanation of how to select an object.
- **No profiler data** — Prompt to run a project.

## Tutorials

See [docs/tutorials.md](../tutorials.md) for step-by-step guides covering
creating a scene, adding objects and components, transforming objects,
assigning scripts, running a game, debugging and exporting.

---

# SOURCE: docs/troubleshooting.md

# Troubleshooting

## `star` or `star-engine` is not recognized

The console script may be in the active interpreter's `Scripts` directory.
Activate a virtual environment or add the Python user Scripts directory to
Windows `Path`.

## Pygame is missing

Install:

```powershell
python -m pip install -e ".[engine]"
```

## PySide6 is missing

Install:

```powershell
python -m pip install -e ".[studio]"
```

## Script path rejected

STAR scripts must use `.st`, be below the configured project root and use
relative paths. Absolute script paths and `../` traversal are rejected.

## Asset missing

Asset paths are relative to the configured asset directory, normally
`assets/`. Missing and outside-root assets raise `AssetError`.

## Export executable cannot find files

Run `star-engine check PROJECT`, build again, and verify the entry script,
assets, scripts and scenes are below the project root. Secret, test and
symlinked files are intentionally excluded.

---

# SOURCE: docs/tutorials.md

# Tutorials

## Hello world

Create `hello.st`:

```star
show "Hello, STAR!"
```

Run:

```powershell
star hello.st
```

## Counter

```star
remember count as 0
repeat while count is less than 5
change count by 1
show count
end
```

## Collection inventory

```star
remember inventory as ["map", "potion"]
add "key" to inventory
change inventory at 0 to "treasure map"
repeat for each item in inventory
show item
end
```

## Engine project

```powershell
star-engine create MyGame
star-engine check MyGame
star-engine run MyGame
star-engine build MyGame --output dist
```

## Studio: create a scene

1. Open STAR Studio and choose **File > New / Open Project**.
2. Create a new project or open an existing one.
3. The entry scene (`main`) loads automatically and appears in the Scene tree.
4. Use **File > Save Scene** (`Ctrl+S`) to persist changes.

## Studio: add objects

1. With a project open, click **Create Object** in the Scene tree panel.
2. A new `GameObject` appears in the hierarchy and is selected.
3. Rename it by double-clicking its name in the Scene tree.
4. Select another object and drag it onto a parent to reparent it, or use
   **Delete Object** to remove it.

## Studio: add components

1. Select an object in the Scene tree.
2. Open the Inspector panel.
3. In the **Components** section, click **Add Component** and enter a type
   (for example `SpriteComponent`).
4. Edit the component's properties in the Inspector, or click **Remove** to
   delete it.

## Studio: move and transform objects

1. Select an object in the Scene tree or click it in the viewport.
2. Choose **Gizmo > Move**, **Rotate** or **Scale** from the menu.
3. Drag the gizmo handle in the viewport to transform the object.
4. Alternatively, edit Position, Rotation and Scale directly in the Inspector.
5. Use **File > Undo** / **Redo** to revert or reapply the change.

## Studio: assign scripts

1. Select an object in the Scene tree.
2. In the Inspector, click **Add Component** and enter a script path
   relative to the project (for example `scripts/player.st`).
3. The script runs on the object during playback. Edit the script in the
   Script editor and save it.

## Studio: run a game

1. Save the scene with **File > Save Scene**.
2. Click **Run > Play** (`F5`) to start playback in the editor.
3. Click **Run > Pause** (`P`) to pause, **Run > Resume** (`R`) to resume, or
   **Run > Stop** (`Shift+F5`) to stop.
4. Click **Run > Restart** to stop and start playback from the current scene.
5. Watch runtime output in the Output panel and live measurements in the
   Profiler panel.

## Studio: debugging

1. Runtime errors appear in the Output panel with source locations
   (`file:line:column`).
2. Click **Run > Stop** to halt a faulting runtime.
3. Fix the script or scene in the editor, save, and click **Run > Play** again.
4. The Profiler panel shows frame time and callback timings while running.

## Studio: export

1. Save the project and scene.
2. Run `star-engine build MyGame --output dist` from the project directory,
   or use the project export command.
3. The produced executable bundles the engine, scripts, assets and STAR
   modules; run it on Windows to launch the packaged game.

---

# SOURCE: examples/blackjack/README.md

# STAR Table Blackjack

A playable terminal Blackjack game written in STAR. It uses STAR modules, actions, optional parameters, recursion-capable action calls, lists, dictionaries, nested data, arithmetic, booleans, loops, loop control, null, interpolation, runtime error handlers, the standard library, and persistent project-local statistics.

## Run

From the repository root, install STAR if needed and run:

```powershell
python -m pip install -e .
star examples\blackjack\main.st
```

Or change to this directory and run:

```powershell
star main.st
```

The game accepts a wager as a JSON number (for example `10`), then prompts for hit/stand and whether to play again. Enter `h` to hit, `s` to stand, and `y`/`n` to continue or stop. Invalid bets use the default bet of 10. A fresh game starts with a balance of 100.

Game statistics are saved to `blackjack_stats.json` beside `main.st`. The `files` standard module confines this save file to the game project directory. Delete that specific save file to reset a previous session.

## Rules

- One standard 52-card deck is shuffled each round.
- Number cards count as their rank; J/Q/K count as 10; aces count as 11 or 1 to avoid busting.
- Dealer stands on 17.
- Natural Blackjack pays 3:2; other wins pay 1:1; pushes return the wager.
- Splitting, insurance, and doubling down are not included.

## Project layout

- `main.st` — interactive game loop, wager validation, outcomes, and save data.
- `modules/dealer.st` — deck creation, drawing, hand scoring, and card display.
- `host_api_example.py` — demonstrates optional host event integration for embedding apps. This is separate from the standalone game CLI because the host is provided by an embedding application.
- `test_blackjack.py` — smoke/integration tests that run the STAR source with controlled input and a deterministic deck.

The standalone STAR game does not require the host API or any NVIDIA service.

---

# SOURCE: examples/star_adventure/README.md

# STAR Adventure

`STAR Adventure` is a mostly `.st` scripted collectible game for STAR Engine V0.7.

Run from the project directory:

```powershell
star-engine run examples\star_adventure\main.st
```

Controls:

- `W`, `A`, `S`, `D`: move the player
- `Enter`: start or return to the menu
- Close the window to quit

The menu, adventure, and completion scenes are selected by [main.st](main.st). Scene controllers and gameplay live in [scripts/](scripts/). The PNG images are original generated placeholder art included with the project.

---

# SOURCE: LANGUAGE_SPEC.md

# STAR Language 1.0 Language Specification

## Grammar (EBNF)

The following is a high-level implemented grammar. Keywords are
case-insensitive; identifiers are case-sensitive.

```ebnf
program       ::= statement* EOF ;
statement     ::= variable | assignment | output | if | repeat | action |
                  call | return | try | import ;
variable      ::= "remember" identifier "as" expression ;
assignment    ::= ("set" target "to" expression)
                | ("change" target ("to" | "by") expression) ;
target        ::= identifier collection_suffix* ;
output        ::= "show" expression ;
if            ::= "if" expression ("otherwise" statement*)? "end" ;
repeat        ::= fixed_repeat | while_repeat | until_repeat | for_each ;
fixed_repeat  ::= ("repeat" "("? integer ")"? "times") statement* "end" ;
while_repeat  ::= "repeat" "while" expression statement* "end" ;
until_repeat  ::= "repeat" "until" expression statement* "end" ;
for_each      ::= "repeat" "for" "each" identifier "in" expression
                  statement* "end" ;
action        ::= "create" "action" identifier "(" parameters? ")"
                  statement* "end" ;
parameters    ::= parameter ("," parameter)* ;
parameter     ::= identifier ("as" expression)? ;
call          ::= "do" call_expression ;
return        ::= "return" expression? ;
try           ::= "try" statement* "handle" "error" "as" identifier
                  statement* "end" ;
import        ::= "use" ("host" identifier | string | identifier) "as" identifier ;
expression    ::= or_expression ;
or_expression ::= and_expression ("OR" and_expression)* ;
and_expression::= comparison ("AND" comparison)* ;
comparison    ::= additive (comparison_phrase additive)? ;
comparison_phrase
              ::= "is equal to" | "is not equal to"
                | "is greater than" | "is less than"
                | "is greater than or equal to"
                | "is less than or equal to" ;
additive      ::= multiplicative (("+" | "-") multiplicative)* ;
multiplicative::= unary (("*" | "/" | "%") unary)* ;
unary         ::= ("+" | "-" | "NOT") unary
                | primary ;
primary       ::= integer | float | string | "true" | "false" | "null"
                | identifier | list | dictionary | call_expression
                | "(" expression ")" ;
collection_suffix
              ::= "." identifier | "at" expression
                | "[" expression "]" ;
```

This specification describes the implemented STAR interpreter. Keywords are case-insensitive; identifiers are case-sensitive. Identifiers start with a letter or underscore and continue with letters, digits, or underscores. Programs use UTF-8. Statements end at a newline; indentation is optional except that `star fmt` emits four-space block indentation. `#` comments continue to end of line.

## Values and variables

The value types are integer, floating-point number, string, boolean, null, list, and dictionary. Booleans are `true` and `false`; the null value is `null`. Strings use single or double quotes and support `\\`, `\"`, `\'`, `\n`, `\r`, and `\t` escapes.

```star
remember score as 10
remember player_name as "Alex"
remember ready as true
remember absent as null
set score to 20
change score by 1
```

`remember` declares once in the current environment. `set` and `change` update existing variables. Arithmetic `change name by amount` requires numeric values. A `change target to value` or `set target to value` updates an existing collection element.
`change collection_target by amount` reads and updates an existing collection element, evaluating its target once.

Scope is lexical: the top-level program and each imported module have separate environments. Each action call gets a local environment parented by its definition environment; it can read and update visible outer variables. Actions can recursively call themselves. `repeat for each` creates an iteration-local name, and a `handle error` block receives its error variable in a handler-local environment. `if` and ordinary repeat bodies execute in their enclosing environment, preserving v0.x behavior.

## Expressions and operators

Parentheses group expressions. Precedence, high to low:

1. Function calls, property access, indexing, unary `+`, unary `-`, and `NOT`
2. `*`, `/`, `%`
3. `+`, `-`
4. `is equal to`, `is not equal to`, `is greater than`, `is less than`, `is greater than or equal to`, `is less than or equal to`
5. `AND`
6. `OR`

Logical operators require booleans and short-circuit. Conditions in `if`, `repeat while`, and `repeat until` must evaluate to booleans. Arithmetic operators require numbers, except `+` also concatenates two strings. Division returns a floating-point number. Ordered comparisons require numbers. Equality requires the same type; lists and dictionaries compare recursively by value, with strict type equality for nested items.

Strings support `${expression}` interpolation. The expression is parsed as STAR and formatted as a STAR value; interpolation is not source-code evaluation.

## Conditions

```star
if score is greater than or equal to 50 AND ready
show "Passed"
otherwise
show "Try again"
end
```

## Repetition

```star
repeat 3 times
show "fixed"
end

repeat while score is less than 10
change score by 1
end

repeat until score is equal to 10
change score by 1
end

repeat for each item in inventory
show item
end
```

Fixed counts are non-negative integers. Collection iteration visits list values or dictionary keys in insertion order, over a snapshot. Nested loops are supported. `continue repeating` skips the remainder of the current iteration; `stop repeating` exits the innermost loop. Both are runtime errors outside a loop. A configurable execution-step limit prevents runaway programs.

## Actions

Parameters are positional. Optional parameters use `as` defaults, after all required parameters. Defaults are evaluated at call time from left to right, with earlier parameters in scope.

```star
create action greet(name as "World", greeting as "Hello")
return "${greeting}, ${name}!"
end

show greet()
show greet("STAR")
```

Actions without a `return` produce `null`. Bare `return` also returns `null`. Actions can be invoked in expressions or as statements with `do`.

## Collections

```star
remember items as ["sword", "shield"]
remember player as {
name: "Alex"
health: 100
}
show items at 0
show player.name
change player.health to 90
add "potion" to items
remove "shield" from items
```

Lists use zero-based non-negative integer indices and support both `value at index` and `value[index]`. Dictionary keys are strings; use dot access for identifier keys or string-key brackets. Updating a missing item/key is an error. Collection literals create fresh objects; assigning a collection variable aliases the same mutable object. Collections may refer to themselves through mutation; display and interpolation use `<cycle>` for circular references, while JSON encoding reports a STAR error. Nesting is subject to available memory and interpreter recursion limits.

Floating-point values must be finite. Integers are limited to 13,280 bits (about 4,000 decimal digits). Numeric literals or operations outside these supported ranges produce source-located STAR errors.

## Modules

```star
use "lib/math_tools.st" as tools
show tools.square(5)

use math as m
show m.abs(-5)

use host engine as game
show game.score()
```

File imports are relative to the importing file and must resolve inside the entry program's directory. Only `.st` files are importable. Successfully loaded files are cached. Circular imports, unknown files, and path escapes fail with STAR errors. Standard library names are `math`, `random`, `text`, `json`, `files`, `time`, `collections`, and `console`. `console.ask(prompt?)` reads one line of terminal input. `host` imports require an embedding application configured with `HostAPI`.

## Error handling

```star
try
show 10 / 0
handle error as problem
show problem.message
show problem.line
end
```

Handlers catch runtime STAR errors, not syntax errors or interpreter control flow. The handler value is a dictionary containing `kind`, `message`, `line`, `column`, and `stack`. Unhandled errors are source-located; calls add action frames. Normal run mode prints concise STAR errors, while `star debug` traces statements and visible variable values and displays action frames.

## Runtime and security limits

There are no Python `eval`/`exec` execution paths. Standard-library file paths must remain under the entry program directory; reads and writes are capped at 10 MiB. `time.wait` accepts 0–60 seconds. The interpreter limits statement and loop steps (default 100,000, configurable by `--max-steps`) and action nesting (200). Host functions are explicitly registered and receive copied STAR values, not interpreter environments or arbitrary host objects.

---

# SOURCE: LAUNCH_READINESS.md

# STAR v1.0 Launch Readiness

## Audited baseline

- STAR Language v1.0 interpreter, CLI, HostAPI, modules and standard library are implemented.
- STAR Engine through V0.9 has scenes, objects, input, assets, sprites, cameras,
  animation, layers, particles, physics, audio and opt-in profiling.
- V0.7 STAR scripting is implemented and tested.
- V0.9 standalone executable packaging is implemented.
- The existing engine CLI provides demo, audio-check and script-run commands.

## Missing or incomplete for public v1.0

1. Studio viewport is a grid target, not a live Pygame render; selection/gizmo/edit/drag-drop remain incomplete.
2. Inspector does not yet edit live game objects or components.
3. Studio debugging and variable inspection are placeholders/not implemented.
4. Export requires a clean-Windows final visual/audio/save verification.
5. Zensical build is now available and locally successful; navigation/link verification continues.
6. Public licence review and third-party distribution review remain release tasks.

## Implemented launch systems

1. Project manifests, scene JSON and project validation.
2. STAR and trusted `.py` scripting backends through a shared registry.
3. Engine CLI project creation/check/run/build/clean commands.
4. Recursive project export collection with secret, test, build and symlink exclusions.
5. Studio project manager, docks, script tabs, file tree, scene tree and runtime start/stop shell.
6. Zensical documentation source and local build.

## Known risks

- Python scripts are trusted code and must not be represented as sandboxed.
- Pygame and Pyside6 are optional desktop dependencies.
- Qt/Pygame off-screen integration must not embed an SDL window directly.
- V0.8 project/export is implemented and verified; keep the built executable current with the release.
- Large scene and 5,000-object benchmarks require controlled memory limits.

## Architecture sequence

1. Project model, serialization and validation.
2. Shared scripting backend interfaces and Python trusted backend.
3. CLI create/run/check/build integration.
4. Studio shell and project/scene editors.
5. Documentation site and example validation.
6. Full tests, builds and release checklist.

---

# SOURCE: README.md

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

---

# SOURCE: RELEASE_CHECKLIST.md

# STAR v1.1 Release Checklist

## STAR Studio 1.1 - Frontend and UX Overhaul

- [x] Welcome screen with New Project, Open Project, Recent Projects
- [x] Project creation and opening through GUI
- [x] Professional menu bar with File, Edit, Scene, Game, View, Help
- [x] Toolbar with icons, tooltips, keyboard shortcuts (V/W/E/R for gizmos)
- [x] Viewport with world grid, axes, origin crosshair, selection highlight
- [x] Scene Tree with object icons, active/inactive indicators, search/filter
- [x] Inspector with collapsible sections, spin box controls, undo/redo
- [x] Bottom tabbed workspace: Output, Debugger, Profiler panels
- [x] Runtime state-aware toolbar actions (Play/Pause/Resume/Stop)
- [x] Workspace reset support
- [x] Purposeful empty states for all major panels
- [x] All existing engine functionality preserved
- [x] Full regression suite passes (307 tests, 306 passed, 1 skipped)
- [x] Python compilation passed for all Studio modules

## Required verification

- [x] Full STAR Language and engine regression suite passes.
- [x] Project create/open/check workflows pass.
- [x] Project build workflow verified with a Windows/PyInstaller smoke build.
- [x] STAR and Python script backends pass lifecycle tests.
- [x] Studio opens off-screen and project dialogs work.
- [x] Scripted adventure runs headlessly and in packaged execution.
- [x] Documentation example checker passes.
- [x] Zensical documentation build completed locally with no issues.
- [x] Documentation link/executable-example tests added.
- [x] Export collection recursive inclusion and secret/test/symlink exclusions tested.
- [x] Third-party licence review complete (deps: PySide6 6.12.0 LGPL, Pygame CE 2.5.8 MPL-2.0, Pymunk 7.4.0 MIT).
- [x] Windows engine executable help/version/adventure smoke tests pass.
- [ ] Final clean-Windows audio/save/asset verification complete.
- [x] Release notes and package/runtime versions agree for STAR and Engine 1.0.0.

## Release artifacts

- [x] STAR Studio Windows app: `dist-v1.1-final/STAR Studio.exe` (64.8 MB, single-file, bundled PySide6 Qt platform plugins, rebuilt with 1.1 UI)
- [x] Build spec: `star-studio.spec`
- [x] Launcher: `star_studio_launcher.py`
- [x] Icon system: `star_studio/icons/` (30 SVG icons)
- [x] Theme system: `star_studio/theme.py` (centralized dark theme)

---

# SOURCE: RELEASE_NOTES.md

# STAR v1.0 Release Notes

STAR v1.0 combines the STAR Language interpreter, STAR Engine and STAR Studio.

## Included

- STAR Language CLI and interpreter.
- Controlled STAR scripting.
- Optional trusted Python scripting backend.
- Shared project model and CLI project workflows.
- STAR Studio application shell and core panels.
- Pygame/Pymunk 2D engine.
- Profiling and benchmark infrastructure.
- Windows executable packaging support.

## Current release limitations

- STAR Studio is a desktop shell; live scene object editing, gizmos and a live
  Pygame viewport are not included.
- Python scripting is trusted code and not sandboxed.
- Exported projects require final clean-Windows visual/audio/save verification.

## Trust and security

Python scripts execute with normal Python process privileges and are not
sandboxed. Open only trusted third-party projects. STAR scripts remain
project-confined and use validated engine handles.

---
