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
- Final standalone build: [STAR Studio.exe](dist-v1.2-native/STAR%20Studio.exe), 67,933,975 bytes, built with PyInstaller 6.22.3 from the updated PySide6 workspace.
- Packaged startup smoke passed with `QT_QPA_PLATFORM=offscreen` and dummy SDL video/audio drivers; the app remained running for 8 seconds.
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
    controls, keyboard shortcuts, and undo/redo. Earlier visual iterations
    used blue accents and a permanently split viewport/script area; those are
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
- Python compilation passed for the updated Studio and test modules.
- Project export smoke build produced a Windows executable.
- `dist-v1.0-final\star-engine.exe` is 29,495,208 bytes and reports STAR Engine 1.0.0.
- Headless STAR Adventure and off-screen Studio smoke tests passed.
- Benchmarks are recorded, but no guaranteed FPS claim is made.

#### Not complete or not verified

- Desktop visual inspection remains pending; the available smoke test used Qt's offscreen platform. Obsolete v1.1 executables were removed after closing their confirmed processes; the previous `dist-v1.1-final\MyGame` project was preserved.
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
