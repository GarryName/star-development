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
- Command Palette (`Ctrl+K`) — Search and run available editor commands.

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
- Frame Selected (`F`) / Frame All (`Shift+F`) — Centre the viewport on scene objects.
- Snap Move Gizmo to 10 Units — Toggle snapping for move-gizmo drags.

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
- Output guides for 16:9, 4:3, square, and portrait aspect ratios; guides are editor-only overlays
- Frame Selected (`F`) and Frame All (`Shift+F`)
- Optional 10-unit snapping while moving objects
- Undoable gizmo transforms, committed when the drag finishes

Click an object to select it. Use Ctrl-click or Shift-click in the Scene Tree
to select multiple objects; shared transform and object-property edits apply to
all selected objects as one undoable operation. Components remain individually
editable. Selection synchronizes between the Scene Tree, viewport, and Inspector.

## Scene tree

Displays the scene's object hierarchy with:

- Object icons based on type
- Active/inactive indicators (dimmed for inactive)
- Expand/collapse controls
- Search/filter field matches both object names and tags
- Context menu (create, rename, delete)
- Context actions for duplicate and create-child
- Drag-and-drop reparenting
- Search keeps matching descendants visible with their ancestors
- Expand All and Collapse All

Double-click an object to rename it. All changes mutate the actual SceneModel
and are undoable.

## Inspector

Displays editable properties for the selected object in collapsible sections:

**Object** — Name, tags, Active, Layer, Draw Priority.
**Transform** — Position X/Y, Rotation, Scale X/Y (with spin boxes).
**Components** — List of attached components with Add/Remove actions.

Numeric properties use spin boxes with appropriate ranges. Changes are applied
immediately to the scene model and participate in undo/redo.
The TileMap component accepts an image path relative to `assets/`, tile width
and height, and semicolon-separated `column,row=tile_id` entries (for example
`0,0=0; 1,0=2`). Tile IDs are zero-based, left-to-right across the atlas.

Scene edits show as unsaved in the window title, autosave after a short pause,
and prompt before closing or switching projects if an edit is still pending.
`Ctrl+S` saves immediately. Undo and redo refresh the hierarchy, viewport and
Inspector together.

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
