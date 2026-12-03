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
