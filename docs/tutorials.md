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
