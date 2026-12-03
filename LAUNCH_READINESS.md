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
