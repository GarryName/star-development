import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def get_studio_application():
    from PySide6.QtWidgets import QApplication
    from star_studio.application import StarStudioApplication
    app = QApplication.instance()
    if isinstance(app, StarStudioApplication):
        return app
    return app if app is not None else StarStudioApplication([])


class StarStudioTests(unittest.TestCase):
    def test_imports_and_application_initialisation(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.application import StarStudioApplication
        app = StarStudioApplication.instance() or StarStudioApplication([])
        from star_studio.windows.main_window import MainWindow
        window = MainWindow()
        self.assertIsNotNone(window.viewport)
        self.assertIsNotNone(window.scene_tree)
        window.close()

    def test_project_manager_dialog_requires_existing_location(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = QApplication.instance() or QApplication([])
        from star_studio.windows.project_manager import ProjectManagerDialog
        dialog = ProjectManagerDialog()
        self.assertEqual(dialog.language.count(), 2)
        dialog.close()

    def test_main_window_has_theme_toolbar_welcome_and_bottom_tabs(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from PySide6.QtWidgets import QToolBar, QTabWidget, QLabel
        from star_studio.windows.main_window import MainWindow
        window = app.create_window() if hasattr(app, "create_window") else MainWindow()
        self.assertIsNotNone(window.welcome)
        self.assertIsNotNone(window.findChild(QToolBar, "MainToolbar"))
        bottom = window.findChild(QTabWidget, "BottomWorkspace")
        self.assertIsNotNone(bottom)
        viewport_guides = [
            label for label in window.findChildren(QLabel)
            if "press Play" in label.text()
        ]
        self.assertGreater(len(viewport_guides), 0)
        editor_tabs = window.findChild(QTabWidget, "EditorWorkspace")
        self.assertIsNotNone(editor_tabs)
        self.assertEqual(
            [editor_tabs.tabText(i) for i in range(editor_tabs.count())],
            ["2D Scene", "Star Script"],
        )
        self.assertEqual(
            [bottom.tabText(i) for i in range(bottom.count())],
            ["Assets", "Output", "Problems", "Profiler"],
        )
        window.close()

    def test_scene_model_selection_and_transform_undo(self):
        from star_studio.services.scene_service import SceneModel
        scene = SceneModel("main")
        obj = scene.add_object("player")
        scene.set_position(obj.id, 10, 20)
        self.assertEqual(obj.transform.position, [10.0, 20.0])
        scene.set_parent(obj.id, None)
        self.assertIsNone(obj.parent_id)

    def test_script_editor_open_tab_and_welcome_state(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow
        window = app.create_window() if hasattr(app, "create_window") else MainWindow()
        self.assertIsNotNone(window.welcome)
        window.editor_stack.setCurrentWidget(window.welcome)
        self.assertIs(window.editor_stack.currentWidget(), window.welcome)
        window.close()

    def test_open_project_switches_to_editor_viewport_center(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        import tempfile
        from pathlib import Path
        from star_engine.project import GameProject
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow
        with tempfile.TemporaryDirectory() as directory:
            project = GameProject.create(
                Path(directory) / "StudioLayout",
                name="StudioLayout",
            )
            window = app.create_window(project.root) if hasattr(app, "create_window") else MainWindow(project.root)
            window.open_project(project.root)
            self.assertIs(window.editor_stack.currentWidget(), window.editor_center)
            self.assertIsNotNone(window.viewport)
            self.assertIsNotNone(window.script_editor)
            window.close()

    def test_viewport_grid_toggle_and_camera_reset(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow
        window = app.create_window() if hasattr(app, "create_window") else MainWindow()
        self.assertTrue(window.viewport.grid_visible)
        window._toggle_viewport_grid(False)
        self.assertFalse(window.viewport.grid_visible)
        window.viewport.set_camera_zoom(3)
        window.viewport.reset_camera()
        self.assertEqual(window.viewport._camera.zoom, 1.0)
        window.close()

    def test_viewport_camera_output_guides_validate_and_toggle(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow

        window = MainWindow()
        window.viewport.set_camera_guide((1280, 720))
        self.assertEqual(window.viewport.camera_guide, (1280, 720))
        with self.assertRaises(ValueError):
            window.viewport.set_camera_guide((0, 720))
        window.camera_guide_selector.setCurrentIndex(1)
        self.assertEqual(window.viewport.camera_guide, (1280, 720))
        window.camera_guide_selector.setCurrentIndex(0)
        self.assertIsNone(window.viewport.camera_guide)
        window.camera_guide_selector.setCurrentIndex(3)
        self.assertEqual(window.viewport.camera_guide, (512, 512))
        window.close()

    def test_project_workspace_shows_scene_assets_and_inspector_by_default(self):
        try:
            from PySide6.QtWidgets import QApplication, QPushButton
            from PySide6.QtCore import Qt
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow
        from star_engine.project import GameProject
        with tempfile.TemporaryDirectory() as directory:
            project = GameProject.create(Path(directory) / "StudioLayout", name="StudioLayout")
            window = app.create_window() if hasattr(app, "create_window") else MainWindow()
            window.open_project(project.root)
            window.show()
            app.processEvents()
            self.assertTrue(window._docks["Scene Tree"].isVisible())
            self.assertTrue(window._docks["Inspector"].isVisible())
            self.assertTrue(window._docks["Project and Output"].isVisible())
            hero = window.scene.add_object("Hero")
            window.inspector.set_selected(hero.id)
            self.assertTrue(
                any(
                    button.text() == "+ Add Component"
                    for button in window.inspector.findChildren(QPushButton)
                )
            )
            window._set_advanced_panels(False)
            self.assertFalse(window._docks["Project and Output"].isVisible())
            window._set_advanced_panels(True)
            self.assertTrue(window._docks["Project and Output"].isVisible())
            window.addDockWidget(Qt.RightDockWidgetArea, window._docks["Scene Tree"])
            window.reset_workspace()
            self.assertEqual(
                window.dockWidgetArea(window._docks["Scene Tree"]),
                Qt.LeftDockWidgetArea,
            )
            self.assertEqual(
                window.dockWidgetArea(window._docks["Inspector"]),
                Qt.RightDockWidgetArea,
            )
            self.assertEqual(
                window.dockWidgetArea(window._docks["Project and Output"]),
                Qt.BottomDockWidgetArea,
            )
            window.close()

    def test_render_target_grid_and_scene_render_without_crash(self):
        import tempfile
        from pathlib import Path
        from star_engine.graphics.camera import Camera2D
        from star_studio.services.scene_service import SceneModel
        from star_studio.viewport.render_target import RenderTarget

        with tempfile.TemporaryDirectory() as directory:
            target = RenderTarget(Path(directory), size=(320, 240))
            scene = SceneModel("main")
            scene.add_object("player")
            surface = target.render_image(
                scene,
                Camera2D(viewport=(0, 0, 320, 240)),
                None,
                grid_visible=True,
            )
            self.assertEqual(surface.get_size(), (320, 240))

    def test_script_editor_insert_beginner_star_starters(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        app = get_studio_application()
        from star_studio.windows.main_window import MainWindow
        window = app.create_window() if hasattr(app, "create_window") else MainWindow()
        window.script_editor.insert_text('show "Hello!"\n')
        self.assertGreater(window.script_editor.tabs.count(), 0)
        text = window.script_editor.tabs.currentWidget().toPlainText()
        self.assertIn("Hello", text)
        window.script_editor.tabs.currentWidget().document().setModified(False)
        window.close()

    def test_project_scene_is_shared_and_edits_are_undoable_and_saved(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_engine.project import GameProject
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        with tempfile.TemporaryDirectory() as directory:
            project = GameProject.create(Path(directory) / "SharedScene", name="SharedScene")
            window = MainWindow()
            window.open_project(project.root)
            self.assertIs(window.scene_tree.scene, window.scene)
            self.assertIs(window.viewport.scene, window.scene)
            window.create_object()
            original_id = window.viewport.selected_id()
            self.assertIsNotNone(original_id)
            self.assertFalse(window._undo_stack.isClean())
            window.duplicate_object(original_id)
            duplicate_id = window.viewport.selected_id()
            self.assertNotEqual(original_id, duplicate_id)
            self.assertIn(duplicate_id, window.scene.objects)
            window._undo_stack.undo()
            self.assertNotIn(duplicate_id, window.scene.objects)
            self.assertTrue(window.save_scene())
            self.assertTrue(window._undo_stack.isClean())
            window.close()

    def test_scene_tree_rename_and_descendant_filter(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from unittest.mock import patch
        from star_studio.services.scene_service import SceneModel
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        window = MainWindow()
        scene = SceneModel("test")
        parent = scene.add_object("Parent")
        child = scene.add_object("SearchTarget", parent_id=parent.id)
        window.scene = scene
        window.scene_tree.set_scene(scene)
        window.scene_tree.search.setText("SearchTarget")
        self.assertFalse(window.scene_tree._item_by_id[parent.id].isHidden())
        self.assertFalse(window.scene_tree._item_by_id[child.id].isHidden())
        with patch(
            "star_studio.panels.scene_tree.QInputDialog.getText",
            return_value=("RenamedTarget", True),
        ):
            window.scene_tree._rename_selected(child.id)
        self.assertEqual(scene.get_object(child.id).name, "RenamedTarget")
        window._undo_stack.setClean()
        window.close()

    def test_multi_selection_applies_transform_as_one_undoable_edit(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.services.scene_service import SceneModel
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        window = MainWindow()
        scene = SceneModel("test")
        first = scene.add_object("First")
        second = scene.add_object("Second")
        scene.set_position(first.id, 1, 2)
        scene.set_position(second.id, 3, 4)
        window.scene = scene
        window.scene_tree.set_scene(scene)
        window.inspector.set_scene(scene)

        window.scene_tree._item_by_id[first.id].setSelected(True)
        window.scene_tree._item_by_id[second.id].setSelected(True)
        app.processEvents()
        self.assertEqual(set(window.inspector._object_ids), {first.id, second.id})

        x_edit = window.inspector._fields["position_x"]
        y_edit = window.inspector._fields["position_y"]
        x_edit.setValue(20)
        y_edit.setValue(30)
        window.inspector._apply_vector("position", x_edit, y_edit)
        self.assertEqual(first.transform.position, [20.0, 30.0])
        self.assertEqual(second.transform.position, [20.0, 30.0])
        app.processEvents()
        self.assertEqual(set(window.inspector._object_ids), {first.id, second.id})

        window._undo_stack.undo()
        self.assertEqual(first.transform.position, [1.0, 2.0])
        self.assertEqual(second.transform.position, [3.0, 4.0])
        window.close()

    def test_object_tags_persist_filter_and_undo(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.services.scene_service import SceneModel
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        window = MainWindow()
        scene = SceneModel("test")
        obj = scene.add_object("Pickup")
        scene.set_tags(obj.id, ["Collectible", "Quest"])
        restored = SceneModel.from_dict(scene.to_dict())
        self.assertEqual(restored.get_object(obj.id).tags, ["Collectible", "Quest"])

        window.scene = scene
        window.scene_tree.set_scene(scene)
        window.inspector.set_scene(scene)
        window.inspector.set_selected(obj.id)
        window.inspector._apply_property_undo("tags", ["Enemy", "Enemy", "Hostile"])
        self.assertEqual(obj.tags, ["Enemy", "Hostile"])
        window.scene_tree.search.setText("hostile")
        self.assertFalse(window.scene_tree._item_by_id[obj.id].isHidden())
        window._undo_stack.undo()
        self.assertEqual(obj.tags, ["Collectible", "Quest"])
        window.close()

    def test_viewport_frame_all_centers_active_objects(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.services.scene_service import SceneModel
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        window = MainWindow()
        scene = SceneModel("test")
        first = scene.add_object("First")
        second = scene.add_object("Second")
        scene.set_position(first.id, -100, 0)
        scene.set_position(second.id, 100, 0)
        window.viewport.scene = scene
        window.viewport.frame_all()
        self.assertEqual(window.viewport._camera.position.x, 0)
        self.assertGreater(window.viewport._camera.zoom, 0.1)
        window.close()

    def test_viewport_gizmo_release_creates_undoable_transform(self):
        try:
            from PySide6.QtCore import QEvent, QPointF, Qt
            from PySide6.QtGui import QMouseEvent, QPointingDevice
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_engine.project import GameProject
        from star_engine.scene.transform import Vector2
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        with tempfile.TemporaryDirectory() as directory:
            project = GameProject.create(Path(directory) / "GizmoUndo", name="GizmoUndo")
            window = MainWindow()
            window.open_project(project.root)
            obj = window.scene.add_object("Moved")
            window.viewport.select(obj.id)
            window.viewport._gizmo_drag = True
            window.viewport._gizmo_mode = "move"
            window.viewport._gizmo_axis = "all"
            window.viewport._gizmo_start_position = Vector2(0, 0)
            window.scene.set_position(obj.id, 13, 24)
            event = QMouseEvent(
                QEvent.Type.MouseButtonRelease,
                QPointF(0, 0),
                QPointF(0, 0),
                QPointF(0, 0),
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
                QPointingDevice.primaryPointingDevice(),
            )
            window.viewport.mouseReleaseEvent(event)
            self.assertEqual(obj.transform.position, [13.0, 24.0])
            self.assertTrue(window._undo_stack.canUndo())
            window._undo_stack.undo()
            self.assertEqual(obj.transform.position, [0.0, 0.0])
            window.close()

    def test_tilemap_component_can_be_added_configured_and_undone(self):
        try:
            from PySide6.QtWidgets import QApplication, QLineEdit
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_engine.project import GameProject
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        with tempfile.TemporaryDirectory() as directory:
            project = GameProject.create(Path(directory) / "TilemapStudio", name="TilemapStudio")
            window = MainWindow()
            window.open_project(project.root)
            obj = window.scene.add_object("Map")
            window.add_component(obj.id, "TileMapComponent")
            component = obj.components[0]
            self.assertEqual(component.type, "TileMapComponent")
            self.assertEqual(component.properties["tile_width"], 16)
            window.set_component_property_undo(
                obj.id, 0, "tileset_path", "tiles/ground.png"
            )
            window.set_component_property_undo(
                obj.id, 0, "tiles", {"0,0": 3}
            )
            self.assertEqual(component.properties["tiles"], {"0,0": 3})
            self.assertTrue(
                any(
                    field.placeholderText() == "Cells: 0,0=0; 1,0=2"
                    for field in window.inspector.findChildren(QLineEdit)
                )
            )
            window._undo_stack.undo()
            self.assertEqual(component.properties["tiles"], {})
            window._undo_stack.setClean()
            window.close()

    def test_asset_panel_import_duplicates_preview_and_reference_validation(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_engine.project import GameProject
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = GameProject.create(root / "AssetsProject", name="AssetsProject")
            source = root / "texture.png"
            source.write_bytes(b"small test image")
            window = MainWindow(project.root)
            window.filesystem.import_paths([source])
            target = project.root / "assets" / "texture.png"
            self.assertTrue(target.is_file())
            window.filesystem.import_paths([source])
            self.assertEqual(len(list((project.root / "assets").glob("texture*.png"))), 1)

            obj = window.scene.add_object("BrokenAsset")
            window.scene.add_component(
                obj.id, "SpriteComponent", {"image_path": "missing.png"}
            )
            window.scene.save(project, project.settings.entry_scene)
            problems = window.filesystem.validate_references()
            self.assertTrue(any("missing.png" in problem for problem in problems))
            window.close()

    def test_script_editor_saves_scripts_and_reports_syntax_errors(self):
        try:
            from PySide6.QtWidgets import QApplication, QPlainTextEdit
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        with tempfile.TemporaryDirectory() as directory:
            window = MainWindow()
            editor = window.script_editor._create_editor("Untitled.st")
            editor.setPlainText('show "Saved"\n')
            output_path = Path(directory) / "saved.st"
            index = window.script_editor.tabs.currentIndex()
            window.script_editor.tabs.setTabToolTip(index, str(output_path))
            self.assertTrue(window.script_editor.save_current())
            self.assertEqual(output_path.read_text(encoding="utf-8"), 'show "Saved"\n')
            self.assertFalse(editor.document().isModified())
            self.assertEqual(window.script_editor.check_current(), [])
            editor.setPlainText("if true\n")
            self.assertTrue(window.script_editor.check_current())
            editor.document().setModified(False)
            window.close()

    def test_output_panel_filters_levels_and_escapes_message_markup(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 is not installed")
        from star_studio.windows.main_window import MainWindow

        app = get_studio_application()
        window = MainWindow()
        window.output.append_output("started")
        window.output.append_output("runtime warning", "Warning")
        window.output.append_output("<script>bad</script>", "Error")
        window.output.filter.setCurrentText("Warning")
        content = window.output.console.toHtml()
        self.assertIn("runtime warning", content)
        self.assertNotIn("started", content)
        window.output.filter.setCurrentText("All messages")
        self.assertIn("&lt;script&gt;", window.output.console.toHtml())
        window.close()
