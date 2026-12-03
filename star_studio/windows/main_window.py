from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QSettings, QUrl, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence, QUndoStack, QDesktopServices
from PySide6.QtWidgets import (
    QMainWindow,
    QDialog,
    QDockWidget,
    QFileDialog,
    QMessageBox,
    QStatusBar,
    QToolBar,
    QToolButton,
    QStackedWidget,
    QWidget,
    QVBoxLayout,
    QTabWidget,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QListWidget,
    QListWidgetItem,
)

from star_engine.project import GameProject, ProjectService
from star_studio.services.commands import (
    AddComponentCommand,
    AddObjectCommand,
    RemoveComponentCommand,
    RemoveObjectCommand,
    RenameObjectCommand,
    SetComponentPropertyCommand,
    SetParentCommand,
    SetPropertyCommand,
    SetTransformCommand,
)
from star_studio.services.scene_service import SceneModel
from star_studio.services.runtime_service import RuntimeService
from star_studio.windows.project_manager import ProjectManagerDialog
from star_studio.windows.welcome_widget import WelcomeWidget
from star_studio.panels.scene_tree import SceneTreePanel
from star_studio.panels.filesystem import FilesystemPanel
from star_studio.panels.inspector import InspectorPanel
from star_studio.panels.output import OutputPanel
from star_studio.panels.profiler import ProfilerPanel
from star_studio.panels.debugger import DebuggerPanel
from star_studio.editors.script_editor import ScriptEditor
from star_studio.viewport.viewport_widget import (
    ViewportWidget,
    GIZMO_MOVE,
    GIZMO_NONE,
    GIZMO_ROTATE,
    GIZMO_SCALE,
)
from star_studio.icons import icon

class MainWindow(QMainWindow):
    def __init__(self, project: Path | None = None) -> None:
        super().__init__()
        self.project: GameProject | None = None
        self.scene: SceneModel | None = None
        self._undo_stack = QUndoStack(self)
        self._syncing_selection = False
        self._undo_stack.indexChanged.connect(self._refresh_after_command)
        self._undo_stack.cleanChanged.connect(self._update_scene_dirty_state)
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._refresh_editors)
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(1200)
        self._autosave_timer.timeout.connect(self.save_scene)
        self._runtime: RuntimeService | None = None
        self._playing = False
        self._paused = False
        self._docks: dict[str, QDockWidget] = {}
        self.setWindowTitle("⭐ STAR Studio")
        icon_path = Path(__file__).resolve().parent.parent.parent / "star_language" / "icon.ico"
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1280, 800)
        self._create_actions()
        self._create_layout()
        self._restore_shortcuts()
        self._apply_accessibility_preferences()
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("No project open")
        self._restore_layout()
        if project is not None:
            self.open_project(project)
        else:
            self._set_welcome_layout()

    def _create_actions(self) -> None:
        menu = self.menuBar()

        # ---- File menu
        file_menu = menu.addMenu("&File")

        self.new_project_action = QAction(icon("new-project"), "&New Project...", self)
        self.new_project_action.setShortcut(QKeySequence("Ctrl+N"))
        self.new_project_action.setStatusTip("Create a new STAR project")
        self.new_project_action.triggered.connect(self.manage_project)
        file_menu.addAction(self.new_project_action)

        self.open_project_action = QAction(icon("open-project"), "&Open Project...", self)
        self.open_project_action.setShortcut(QKeySequence("Ctrl+O"))
        self.open_project_action.setStatusTip("Open an existing STAR project")
        self.open_project_action.triggered.connect(self.manage_project)
        file_menu.addAction(self.open_project_action)

        self.close_project_action = QAction(icon("close"), "&Close Project", self)
        self.close_project_action.setStatusTip("Close the current project")
        self.close_project_action.triggered.connect(self.close_project)
        self.close_project_action.setEnabled(False)
        file_menu.addAction(self.close_project_action)
        file_menu.addSeparator()

        self.save_action = QAction(icon("save"), "&Save All", self)
        self.save_action.setShortcut(QKeySequence.Save)
        self.save_action.setStatusTip("Save the active scene and open scripts")
        self.save_action.triggered.connect(self.save_all)
        self.save_action.setEnabled(False)
        file_menu.addAction(self.save_action)
        self.save_scene_action = QAction("Save Scene", self)
        self.save_scene_action.triggered.connect(self.save_scene)
        self.save_scene_action.setEnabled(False)
        file_menu.addAction(self.save_scene_action)
        self.open_script_action = QAction("Open Script...", self)
        self.open_script_action.setShortcut(QKeySequence("Ctrl+P"))
        self.open_script_action.triggered.connect(self._open_script_dialog)
        file_menu.addAction(self.open_script_action)
        self.new_script_action = QAction("New Script", self)
        self.new_script_action.triggered.connect(self._new_script)
        file_menu.addAction(self.new_script_action)
        self.check_script_action = QAction("Check Current Script", self)
        self.check_script_action.setShortcut(QKeySequence("Ctrl+Shift+K"))
        self.check_script_action.triggered.connect(self._check_current_script)
        file_menu.addAction(self.check_script_action)

        file_menu.addSeparator()

        self.quit_action = QAction(icon("close"), "&Quit", self)
        self.quit_action.setShortcut(QKeySequence.Quit)
        self.quit_action.setStatusTip("Exit STAR Studio")
        self.quit_action.triggered.connect(self.close)
        file_menu.addAction(self.quit_action)

        project_menu = menu.addMenu("&Project")
        self.project_settings_action = QAction("Project Settings...", self)
        self.project_settings_action.triggered.connect(self.edit_project_settings)
        self.project_settings_action.setEnabled(False)
        project_menu.addAction(self.project_settings_action)
        self.build_profiles_action = QAction("Build Profiles...", self)
        self.build_profiles_action.triggered.connect(self.manage_build_profiles)
        self.build_profiles_action.setEnabled(False)
        project_menu.addAction(self.build_profiles_action)
        self.build_project_action = QAction("Build Project...", self)
        self.build_project_action.setShortcut(QKeySequence("Ctrl+B"))
        self.build_project_action.triggered.connect(self.build_project)
        self.build_project_action.setEnabled(False)
        project_menu.addAction(self.build_project_action)
        self.asset_bundle_action = QAction("Export Asset Bundle...", self)
        self.asset_bundle_action.triggered.connect(self.export_asset_bundle)
        self.asset_bundle_action.setEnabled(False)
        project_menu.addAction(self.asset_bundle_action)
        self.source_control_action = QAction("Show Source Control Status", self)
        self.source_control_action.triggered.connect(self.show_source_control_status)
        self.source_control_action.setEnabled(False)
        project_menu.addAction(self.source_control_action)
        self.project_backup_action = QAction("Create Project Backup", self)
        self.project_backup_action.triggered.connect(self.create_backup)
        self.project_backup_action.setEnabled(False)
        project_menu.addAction(self.project_backup_action)

        edit_menu = menu.addMenu("&Edit")

        self.undo_action = QAction(icon("undo"), "&Undo", self)
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.undo_action.setStatusTip("Undo the last change")
        self.undo_action.triggered.connect(self._undo_stack.undo)
        self.undo_action.setEnabled(False)
        edit_menu.addAction(self.undo_action)

        self.redo_action = QAction(icon("redo"), "&Redo", self)
        self.redo_action.setShortcut(QKeySequence.Redo)
        self.redo_action.setStatusTip("Redo the last undone change")
        self.redo_action.triggered.connect(self._undo_stack.redo)
        self.redo_action.setEnabled(False)
        edit_menu.addAction(self.redo_action)
        edit_menu.addSeparator()
        self.command_palette_action = QAction("Command Palette...", self)
        self.command_palette_action.setShortcut(QKeySequence("Ctrl+K"))
        self.command_palette_action.triggered.connect(self._show_command_palette)
        edit_menu.addAction(self.command_palette_action)

        self.settings_action = QAction(icon("settings"), "&Preferences...", self)
        self.settings_action.setStatusTip("Open editor preferences")
        self.settings_action.setEnabled(True)
        self.settings_action.triggered.connect(self.open_preferences)
        edit_menu.addAction(self.settings_action)

        scene_menu = menu.addMenu("&Scene")

        self.create_object_action = QAction(icon("add-object"), "Create Object", self)
        self.create_object_action.setStatusTip("Create a new game object in the scene")
        self.create_object_action.triggered.connect(self.create_object)
        self.create_object_action.setEnabled(False)
        scene_menu.addAction(self.create_object_action)

        self.delete_object_action = QAction(icon("delete"), "Delete Selected Object", self)
        self.delete_object_action.setShortcut(QKeySequence.Delete)
        self.delete_object_action.setStatusTip("Delete the selected game object")
        self.delete_object_action.triggered.connect(self._delete_selected_viewport_object)
        self.delete_object_action.setEnabled(False)
        scene_menu.addAction(self.delete_object_action)

        # ---- Game menu
        game_menu = menu.addMenu("&Game")

        self.play_action = QAction(icon("play"), "&Play", self)
        self.play_action.setShortcut(QKeySequence("F5"))
        self.play_action.setStatusTip("Start project playback")
        self.play_action.triggered.connect(self.play_project)
        game_menu.addAction(self.play_action)

        self.pause_action = QAction(icon("pause"), "&Pause", self)
        self.pause_action.setShortcut(QKeySequence("F6"))
        self.pause_action.setStatusTip("Pause project playback")
        self.pause_action.triggered.connect(self.pause_project)
        self.pause_action.setEnabled(False)
        game_menu.addAction(self.pause_action)

        self.resume_action = QAction(icon("play"), "&Resume", self)
        self.resume_action.setShortcut(QKeySequence("R"))
        self.resume_action.setStatusTip("Resume project playback")
        self.resume_action.triggered.connect(self.resume_project)
        self.resume_action.setEnabled(False)
        game_menu.addAction(self.resume_action)

        self.stop_action = QAction(icon("stop"), "&Stop", self)
        self.stop_action.setShortcut(QKeySequence("Shift+F5"))
        self.stop_action.setStatusTip("Stop project playback")
        self.stop_action.triggered.connect(self.stop_project)
        self.stop_action.setEnabled(False)
        game_menu.addAction(self.stop_action)

        self.restart_action = QAction(icon("restart"), "&Restart", self)
        self.restart_action.setStatusTip("Stop and restart project playback")
        self.restart_action.triggered.connect(self.restart_project)
        self.restart_action.setEnabled(False)
        game_menu.addAction(self.restart_action)

        # ---- View menu
        view_menu = menu.addMenu("&View")

        reset_layout_action = QAction(icon("refresh"), "&Reset Workspace", self)
        reset_layout_action.setStatusTip("Reset dock layout to default")
        reset_layout_action.triggered.connect(self.reset_workspace)
        view_menu.addAction(reset_layout_action)
        view_menu.addSeparator()
        advanced_action = QAction("Project and Output Panel", self)
        advanced_action.setCheckable(True)
        advanced_action.setChecked(True)
        advanced_action.triggered.connect(self._set_advanced_panels)
        view_menu.addAction(advanced_action)
        self.advanced_panels_action = advanced_action
        grid_action = QAction(icon("grid"), "&Grid", self)
        grid_action.setCheckable(True)
        grid_action.setChecked(True)
        grid_action.triggered.connect(self._toggle_viewport_grid)
        view_menu.addAction(grid_action)
        zoom_reset_action = QAction(icon("select"), "&Reset Camera", self)
        zoom_reset_action.triggered.connect(self._reset_viewport_camera)
        view_menu.addAction(zoom_reset_action)
        frame_selected_action = QAction("Frame Selected", self)
        frame_selected_action.setShortcut(QKeySequence("F"))
        frame_selected_action.triggered.connect(self._frame_selected)
        view_menu.addAction(frame_selected_action)
        frame_all_action = QAction("Frame All", self)
        frame_all_action.setShortcut(QKeySequence("Shift+F"))
        frame_all_action.triggered.connect(self._frame_all)
        view_menu.addAction(frame_all_action)
        snap_action = QAction("Snap Move Gizmo to 10 Units", self)
        snap_action.setCheckable(True)
        snap_action.toggled.connect(self._toggle_snap)
        view_menu.addAction(snap_action)
        self.snap_action = snap_action
        shortcuts_action = QAction("Keyboard Shortcuts...", self)
        shortcuts_action.triggered.connect(self.show_shortcut_editor)
        view_menu.addAction(shortcuts_action)
        new_window_action = QAction("New Project Window", self)
        new_window_action.triggered.connect(self.open_new_window)
        view_menu.addAction(new_window_action)

        # ---- Help menu
        help_menu = menu.addMenu("&Help")

        docs_action = QAction(icon("help"), "&Documentation", self)
        docs_action.setStatusTip("Open STAR Studio documentation")
        docs_action.triggered.connect(self.open_documentation)
        help_menu.addAction(docs_action)

        about_action = QAction(icon("about"), "&About STAR Technologies", self)
        about_action.setStatusTip("Show version information")
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)



    def _create_layout(self) -> None:
        self.scene_tree = SceneTreePanel(self)
        self.filesystem = FilesystemPanel(self)
        self.inspector = InspectorPanel(self)
        self.output = OutputPanel(self)
        self.profiler = ProfilerPanel(self)
        self.debugger = DebuggerPanel(self)
        self.script_editor = ScriptEditor(self)
        self.viewport = ViewportWidget(self)

        self.scene_tree.selection_changed.connect(self._on_scene_selection)
        self.viewport.selection_changed.connect(self._on_viewport_selection)

        scene_dock = self._add_dock("Scene Tree", self.scene_tree, Qt.LeftDockWidgetArea)
        if scene_dock:
            self._add_dock_header_buttons(scene_dock)
        inspector_dock = self._add_dock("Inspector", self.inspector, Qt.RightDockWidgetArea)

        project_tabs = QTabWidget()
        project_tabs.setObjectName("BottomWorkspace")
        project_tabs.addTab(self.filesystem, icon("folder"), "Assets")
        project_tabs.addTab(self.output, icon("info"), "Output")
        project_tabs.addTab(self.debugger, icon("warning"), "Problems")
        project_tabs.addTab(self.profiler, icon("settings"), "Profiler")
        bottom_dock = self._add_dock(
            "Project and Output", project_tabs, Qt.BottomDockWidgetArea
        )

        self.editor_stack = QStackedWidget()
        self.welcome = WelcomeWidget(self)
        self.welcome.project_requested.connect(self.open_project)
        self.editor_stack.addWidget(self.welcome)

        viewport_panel = QWidget()
        viewport_panel.setObjectName("ViewportPanel")
        viewport_layout = QVBoxLayout(viewport_panel)
        viewport_layout.setContentsMargins(0, 0, 0, 0)
        viewport_layout.setSpacing(0)
        viewport_header = QWidget()
        viewport_header.setObjectName("ViewportHeader")
        viewport_header.setFixedHeight(32)
        header_layout = QHBoxLayout(viewport_header)
        header_layout.setContentsMargins(8, 2, 6, 2)
        self.viewport_title = QLabel("2D Viewport")
        self.viewport_title.setObjectName("ViewportTitle")
        header_layout.addWidget(self.viewport_title)
        guide = QLabel("Add things, then press Play to try your game.")
        guide.setObjectName("ViewportGuide")
        header_layout.addWidget(guide)
        header_layout.addStretch()
        camera_guide = QComboBox()
        camera_guide.setObjectName("CameraGuideSelector")
        camera_guide.addItem("Guide: Off", None)
        camera_guide.addItem("16:9  1280 x 720", (1280, 720))
        camera_guide.addItem("4:3  800 x 600", (800, 600))
        camera_guide.addItem("Square  512 x 512", (512, 512))
        camera_guide.addItem("Portrait  720 x 1280", (720, 1280))
        camera_guide.setToolTip("Show an output aspect-ratio guide; this does not change the scene.")
        camera_guide.currentIndexChanged.connect(
            lambda index: self.viewport.set_camera_guide(camera_guide.itemData(index))
        )
        header_layout.addWidget(camera_guide)
        self.camera_guide_selector = camera_guide
        grid_button = QToolButton()
        grid_button.setIcon(icon("grid"))
        grid_button.setCheckable(True)
        grid_button.setChecked(True)
        grid_button.setToolTip("Toggle viewport grid")
        grid_button.clicked.connect(self._toggle_viewport_grid)
        header_layout.addWidget(grid_button)
        reset_button = QToolButton()
        reset_button.setIcon(icon("select"))
        reset_button.setToolTip("Reset camera position and zoom")
        reset_button.clicked.connect(self.viewport.reset_camera)
        header_layout.addWidget(reset_button)
        frame_button = QToolButton()
        frame_button.setIcon(icon("select"))
        frame_button.setToolTip("Frame selected object (F)")
        frame_button.clicked.connect(self._frame_selected)
        header_layout.addWidget(frame_button)
        snap_button = QToolButton()
        snap_button.setText("Snap")
        snap_button.setCheckable(True)
        snap_button.setToolTip("Snap move gizmo to 10-unit increments")
        snap_button.toggled.connect(self._toggle_snap)
        header_layout.addWidget(snap_button)
        self.snap_button = snap_button
        viewport_layout.addWidget(viewport_header)
        viewport_layout.addWidget(self.viewport)

        self.editor_center = QTabWidget()
        self.editor_center.setObjectName("EditorWorkspace")
        self.editor_center.addTab(viewport_panel, icon("camera"), "2D Scene")
        self.editor_center.addTab(self.script_editor, icon("file"), "Star Script")
        self.editor_stack.addWidget(self.editor_center)
        self.setCentralWidget(self.editor_stack)
        self.script_editor.set_document_widget(self.viewport)
        self.resizeDocks([scene_dock, inspector_dock], [220, 270], Qt.Horizontal)
        self.resizeDocks([bottom_dock], [150], Qt.Vertical)

        self._create_toolbar()

    def _create_toolbar(self) -> None:
        toolbar = QToolBar("STAR Studio toolbar", self)
        toolbar.setObjectName("MainToolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(20, 20))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        toolbar.setContentsMargins(4, 2, 4, 2)
        self.addToolBar(toolbar)

        self.save_action.setIcon(icon("save"))
        self.save_action.setText("Save")
        self.save_action.setToolTip("Save scene and open scripts")
        toolbar.addAction(self.save_action)

        undo_action = QAction(icon("undo"), "Undo", self)
        undo_action.setToolTip("Undo the last change")
        undo_action.setShortcut(QKeySequence.Undo)
        undo_action.setStatusTip("Undo the last change")
        undo_action.triggered.connect(self._undo_stack.undo)
        self.undo_action.setEnabled(False)
        toolbar.addAction(undo_action)
        redo_action = QAction(icon("redo"), "Redo", self)
        redo_action.setToolTip("Redo the last undone change")
        redo_action.setShortcut(QKeySequence.Redo)
        redo_action.setStatusTip("Redo the last undone change")
        redo_action.triggered.connect(self._undo_stack.redo)
        self.redo_action.setEnabled(False)
        toolbar.addAction(redo_action)
        toolbar.addSeparator()

        select_action = QAction(icon("select"), "Select", self)
        select_action.setToolTip("Select an object (V)")
        select_action.setCheckable(True)
        select_action.setChecked(True)
        select_action.setShortcut(QKeySequence("V"))
        select_action.setStatusTip("Select objects (V)")
        select_action.triggered.connect(lambda: self.set_gizmo_mode(GIZMO_NONE))
        toolbar.addAction(select_action)
        self.gizmo_move_action = QAction(icon("move"), "", self)
        self.gizmo_move_action.setToolTip("Move selected object (W)")
        self.gizmo_move_action.setCheckable(True)
        self.gizmo_move_action.setShortcut(QKeySequence("W"))
        self.gizmo_move_action.setStatusTip("Move selected object (W)")
        self.gizmo_move_action.triggered.connect(lambda: self.set_gizmo_mode(GIZMO_MOVE))
        toolbar.addAction(self.gizmo_move_action)
        self.gizmo_rotate_action = QAction(icon("rotate"), "", self)
        self.gizmo_rotate_action.setToolTip("Rotate selected object (E)")
        self.gizmo_rotate_action.setCheckable(True)
        self.gizmo_rotate_action.setShortcut(QKeySequence("E"))
        self.gizmo_rotate_action.setStatusTip("Rotate selected object (E)")
        self.gizmo_rotate_action.triggered.connect(lambda: self.set_gizmo_mode(GIZMO_ROTATE))
        toolbar.addAction(self.gizmo_rotate_action)
        self.gizmo_scale_action = QAction(icon("scale"), "", self)
        self.gizmo_scale_action.setToolTip("Scale selected object (R)")
        self.gizmo_scale_action.setCheckable(True)
        self.gizmo_scale_action.setShortcut(QKeySequence("R"))
        self.gizmo_scale_action.setStatusTip("Scale selected object (R)")
        self.gizmo_scale_action.triggered.connect(lambda: self.set_gizmo_mode(GIZMO_SCALE))
        toolbar.addAction(self.gizmo_scale_action)
        toolbar.addSeparator()

        self.create_obj_toolbar_action = QAction(icon("add-object"), "Add Object", self)
        self.create_obj_toolbar_action.setToolTip("Add an object to the scene")
        self.create_obj_toolbar_action.setStatusTip("Create a new game object")
        self.create_obj_toolbar_action.triggered.connect(self.create_object)
        self.create_obj_toolbar_action.setEnabled(False)
        toolbar.addAction(self.create_obj_toolbar_action)
        toolbar.addSeparator()

        toolbar.addAction(self.play_action)
        toolbar.addAction(self.pause_action)
        toolbar.addAction(self.resume_action)
        toolbar.addAction(self.stop_action)

    def _add_dock(self, title: str, widget, area) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setWidget(widget)
        dock.setObjectName(title)
        dock.setAllowedAreas(Qt.AllDockWidgetAreas)
        self.addDockWidget(area, dock)
        self._docks[title] = dock
        return dock

    def _add_dock_header_buttons(self, dock: QDockWidget) -> None:
        from PySide6.QtWidgets import QHBoxLayout, QWidget

        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(4, 2, 4, 2)
        header_layout.setSpacing(4)
        title = QLabel("Scene Tree")
        title.setStyleSheet("font-weight: 600;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        create_btn = QToolButton()
        create_btn.setIcon(icon("add-object"))
        create_btn.setToolTip("Create Object")
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.clicked.connect(self.create_object)

        delete_btn = QToolButton()
        delete_btn.setIcon(icon("delete"))
        delete_btn.setToolTip("Delete Object")
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.clicked.connect(self._delete_selected_viewport_object)

        header_layout.addWidget(create_btn)
        header_layout.addWidget(delete_btn)
        header_layout.addStretch()

        dock.setTitleBarWidget(header_widget)


    def manage_project(self) -> None:
        dialog = ProjectManagerDialog(self)
        if dialog.exec():
            if dialog.project is not None:
                self.open_project(dialog.project.root)

    def open_project(self, project: Path) -> None:
        if self.project is not None and Path(project).resolve() != self.project.root.resolve():
            if not self._confirm_unsaved_changes():
                return
        try:
            self.project = GameProject.open(project)
            settings = QSettings()
            import json
            raw = settings.value("studio/recent_projects", [])
            if isinstance(raw, str):
                try:
                    raw = json.loads(raw)
                except json.JSONDecodeError:
                    raw = []
            records = [r for r in (raw if isinstance(raw, list) else []) if isinstance(r, dict)]
            records = [r for r in records if str(r.get("path", "")) != str(self.project.root)]
            records.insert(0, {"name": self.project.settings.name, "path": str(self.project.root)})
            settings.setValue("studio/recent_projects", json.dumps(records[:10]))
            self.scene = SceneModel.load(self.project, self.project.settings.entry_scene)
            self.scene_tree.project = self.project
            self.scene_tree.set_scene(self.scene)
            self.filesystem.load_project(self.project)
            self.viewport_title.setText(self.project.settings.name)
            self.inspector.set_scene(self.scene)
            self.viewport.load_project(self.project)
            self.viewport.scene = self.scene
            entry_script = self.project.root / self.project.settings.entry_script
            if entry_script.is_file():
                self.script_editor.open_file(entry_script)
            self.editor_stack.setCurrentWidget(self.editor_center)
            self.editor_center.setCurrentIndex(0)
            self.findChild(QTabWidget, "BottomWorkspace").setCurrentIndex(0)
            self.statusBar().showMessage(str(self.project.root))
            self.setWindowTitle(f"STAR Studio - {self.project.settings.name}")
            self._undo_stack.clear()
            self._undo_stack.setClean()
            self.save_action.setEnabled(True)
            self.save_scene_action.setEnabled(True)
            self.close_project_action.setEnabled(True)
            for action in (
                self.project_settings_action,
                self.build_profiles_action,
                self.build_project_action,
                self.asset_bundle_action,
                self.source_control_action,
                self.project_backup_action,
            ):
                action.setEnabled(True)
            self.create_object_action.setEnabled(True)
            self.delete_object_action.setEnabled(False)
            self.create_obj_toolbar_action.setEnabled(True)
            self._set_beginner_layout()
        except Exception as exc:
            QMessageBox.critical(self, "Could not open project", str(exc))

    def save_scene(self) -> bool:
        if self.project is None or self.scene is None:
            return False
        try:
            self.scene.save(self.project, self.project.settings.entry_scene)
        except Exception as exc:
            self.output.append_output(f"Could not save scene: {exc}")
            self.statusBar().showMessage(f"Save failed: {exc}", 8000)
            return False
        self._autosave_timer.stop()
        self._undo_stack.setClean()
        self.statusBar().showMessage("Scene saved", 3000)
        return True

    def save_all(self) -> bool:
        scene_ok = True if self.project is None else self.save_scene()
        scripts_ok = self.script_editor.save_all()
        return scene_ok and scripts_ok

    def _open_script_dialog(self) -> None:
        self.script_editor.open_dialog()
        self.editor_center.setCurrentWidget(self.script_editor)

    def _new_script(self) -> None:
        self.script_editor.new_file()
        self.editor_center.setCurrentWidget(self.script_editor)

    def _check_current_script(self) -> None:
        errors = self.script_editor.check_current()
        if not errors:
            self.findChild(QTabWidget, "BottomWorkspace").setCurrentIndex(2)

    def open_preferences(self) -> None:
        from PySide6.QtWidgets import QCheckBox, QDialogButtonBox, QFormLayout, QSpinBox

        dialog = QDialog(self)
        dialog.setWindowTitle("STAR Studio Preferences")
        form = QFormLayout(dialog)
        scale = QSpinBox(dialog)
        scale.setRange(75, 150)
        scale.setSuffix("%")
        scale.setValue(int(QSettings().value("studio/ui_scale", 100)))
        high_contrast = QCheckBox(dialog)
        high_contrast.setChecked(
            QSettings().value("studio/high_contrast", False, type=bool)
        )
        form.addRow("Interface scale", scale)
        form.addRow("High-contrast colors", high_contrast)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        QSettings().setValue("studio/ui_scale", scale.value())
        QSettings().setValue("studio/high_contrast", high_contrast.isChecked())
        self._apply_accessibility_preferences()

    def _apply_accessibility_preferences(self) -> None:
        from PySide6.QtGui import QFont
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is None:
            return
        scale = int(QSettings().value("studio/ui_scale", 100))
        font = app.font()
        font.setPointSizeF(max(7.0, 9.0 * scale / 100))
        app.setFont(font)
        high_contrast = QSettings().value("studio/high_contrast", False, type=bool)
        if high_contrast:
            app.setStyleSheet(
                "QWidget { color: #FFFFFF; } QLineEdit, QPlainTextEdit, QTextEdit, "
                "QTreeWidget, QListWidget { background: #000000; color: #FFFFFF; "
                "border: 1px solid #FFFFFF; } QPushButton:focus, QLineEdit:focus "
                "{ outline: 2px solid #FFFF00; }"
            )
        else:
            from star_studio.theme import apply_star_theme
            apply_star_theme(app)

    def open_new_window(self) -> None:
        from star_studio.application import StarStudioApplication

        app = StarStudioApplication.instance()
        if not isinstance(app, StarStudioApplication):
            self.statusBar().showMessage(
                "Opening another project window requires the STAR Studio application.",
                5000,
            )
            return
        app.create_window(self.project.root if self.project is not None else None).show()

    def create_backup(self) -> Path | None:
        if self.project is None:
            self.statusBar().showMessage("Open a project before creating a backup.", 4000)
            return None
        import zipfile
        from datetime import datetime

        backup_dir = self.project.root / "backups"
        backup_dir.mkdir(exist_ok=True)
        target = backup_dir / (
            f"{self.project.settings.name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
        )
        excluded = {".git", ".venv", "venv", "build", "dist", "__pycache__", "backups"}
        try:
            with zipfile.ZipFile(
                target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
            ) as archive:
                for path in self.project.root.rglob("*"):
                    if not path.is_file() or path.is_symlink():
                        continue
                    relative = path.relative_to(self.project.root)
                    if any(part in excluded or part.startswith(".") for part in relative.parts):
                        continue
                    archive.write(path, relative.as_posix())
        except OSError as exc:
            target.unlink(missing_ok=True)
            self.output.append_output(f"Error creating project backup: {exc}")
            return None
        self.output.append_output(f"Created project backup: {target.name}")
        return target

    def show_shortcut_editor(self) -> None:
        from PySide6.QtWidgets import (
            QDialog,
            QDialogButtonBox,
            QFormLayout,
            QKeySequenceEdit,
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("Keyboard Shortcuts")
        form = QFormLayout(dialog)
        actions = [
            action for action in self.findChildren(QAction)
            if action.text().strip() and action is not self.command_palette_action
        ]
        edits = []
        seen = set()
        for action in actions:
            if id(action) in seen:
                continue
            seen.add(id(action))
            edit = QKeySequenceEdit(action.shortcut(), dialog)
            form.addRow(action.text().replace("&", ""), edit)
            edits.append((action, edit))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            shortcuts = {}
            claimed: dict[str, str] = {}
            for action, edit in edits:
                key = action.objectName() or action.text().replace("&", "")
                sequence = edit.keySequence()
                sequence_text = sequence.toString()
                if sequence_text and sequence_text in claimed:
                    QMessageBox.warning(
                        self,
                        "Shortcut conflict",
                        f"{sequence_text} is already assigned to {claimed[sequence_text]}. "
                        f"The shortcut for {key} was not changed.",
                    )
                    continue
                if sequence_text:
                    claimed[sequence_text] = key
                action.setShortcut(sequence)
                shortcuts[key] = sequence.toString()
            QSettings().setValue("studio/shortcuts", shortcuts)

    def _restore_shortcuts(self) -> None:
        settings = QSettings().value("studio/shortcuts", {})
        if not isinstance(settings, dict):
            return
        for action in self.findChildren(QAction):
            key = action.objectName() or action.text().replace("&", "")
            sequence = settings.get(key)
            if sequence:
                action.setShortcut(QKeySequence(str(sequence)))

    def edit_project_settings(self) -> None:
        if self.project is None:
            return
        from PySide6.QtWidgets import QDialogButtonBox, QFormLayout, QSpinBox
        from star_engine.project import ProjectSettings

        current = self.project.settings
        dialog = QDialog(self)
        dialog.setWindowTitle("Project Settings")
        form = QFormLayout(dialog)
        name = QLineEdit(current.name)
        width = QSpinBox()
        width.setRange(1, 16384)
        width.setValue(current.width)
        height = QSpinBox()
        height.setRange(1, 16384)
        height.setValue(current.height)
        fps = QSpinBox()
        fps.setRange(1, 1000)
        fps.setValue(current.target_fps)
        entry_scene = QLineEdit(current.entry_scene)
        entry_script = QLineEdit(current.entry_script)
        for label, field in (
            ("Project name", name),
            ("Window width", width),
            ("Window height", height),
            ("Target FPS", fps),
            ("Entry scene", entry_scene),
            ("Entry script", entry_script),
        ):
            form.addRow(label, field)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            updated = ProjectSettings(
                name=name.text().strip(),
                width=width.value(),
                height=height.value(),
                target_fps=fps.value(),
                entry_scene=entry_scene.text().strip(),
                entry_script=entry_script.text().strip(),
                scripting_language=current.scripting_language,
            )
            if Path(updated.entry_script).is_absolute() or ".." in Path(updated.entry_script).parts:
                raise ValueError("Entry script must be a relative path inside the project.")
            if not (self.project.root / updated.entry_script).is_file():
                raise ValueError(f"Entry script does not exist: {updated.entry_script}")
            self.project.settings = updated
            self.project.save()
            self.setWindowTitle(f"STAR Studio - {updated.name}")
            self.statusBar().showMessage("Project settings saved.", 3000)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Invalid project settings", str(exc))

    def manage_build_profiles(self) -> None:
        if self.project is None:
            return
        from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QFormLayout

        settings = QSettings()
        raw_profiles = settings.value("studio/build_profiles", {})
        profiles = dict(raw_profiles) if isinstance(raw_profiles, dict) else {}
        if not profiles:
            profiles = {"Default": "dist"}
        dialog = QDialog(self)
        dialog.setWindowTitle("Build Profiles")
        form = QFormLayout(dialog)
        profile = QComboBox()
        profile.setEditable(True)
        profile.addItems(sorted(profiles))
        output = QLineEdit()
        output.setPlaceholderText("Output folder, relative to project or absolute")
        form.addRow("Profile", profile)
        form.addRow("Output folder", output)

        def load_profile(name: str) -> None:
            output.setText(str(profiles.get(name, "dist")))

        profile.currentTextChanged.connect(load_profile)
        load_profile(profile.currentText())
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        name = profile.currentText().strip()
        destination = output.text().strip()
        if not name or not destination:
            QMessageBox.warning(self, "Invalid build profile", "Profile name and output folder are required.")
            return
        profiles[name] = destination
        settings.setValue("studio/build_profiles", profiles)
        self._selected_build_profile = name
        self.statusBar().showMessage(f"Saved build profile '{name}'.", 3000)

    def build_project(self) -> Path | None:
        if self.project is None:
            return None
        from star_engine.project import ProjectService

        settings = QSettings()
        profiles = settings.value("studio/build_profiles", {})
        selected = getattr(self, "_selected_build_profile", "Default")
        profiles = profiles if isinstance(profiles, dict) else {}
        destination = Path(str(profiles.get(selected, "dist")))
        if not destination.is_absolute():
            destination = self.project.root / destination
        if not self.save_all():
            return None
        try:
            executable = ProjectService().build(self.project.root, output=destination)
            files = [path for path in self.project.root.rglob("*") if path.is_file()]
            report = destination / "build-report.txt"
            report.write_text(
                f"Project: {self.project.settings.name}\n"
                f"Executable: {executable.name}\n"
                f"Executable bytes: {executable.stat().st_size}\n"
                f"Project files: {len(files)}\n",
                encoding="utf-8",
            )
            self.output.append_output(
                f"Build complete: {executable} ({executable.stat().st_size:,} bytes)"
            )
            return executable
        except Exception as exc:
            self.output.append_output(f"Build error: {exc}")
            QMessageBox.critical(self, "Build failed", str(exc))
            return None

    def export_asset_bundle(self) -> Path | None:
        if self.project is None:
            return None
        import zipfile

        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Asset Bundle", str(self.project.root / "assets.zip"),
            "ZIP archives (*.zip)",
        )
        if not filename:
            return None
        output = Path(filename)
        asset_root = self.project.root / "assets"
        try:
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in asset_root.rglob("*"):
                    if path.is_file() and not path.is_symlink():
                        archive.write(path, path.relative_to(asset_root).as_posix())
        except OSError as exc:
            output.unlink(missing_ok=True)
            QMessageBox.critical(self, "Asset bundle failed", str(exc))
            return None
        self.output.append_output(f"Exported asset bundle: {output}")
        return output

    def show_source_control_status(self) -> str:
        if self.project is None:
            return ""
        import subprocess

        try:
            result = subprocess.run(
                ["git", "-C", str(self.project.root), "status", "--short", "--branch"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            message = f"Could not read source control status: {exc}"
            self.output.append_output(f"Warning: {message}")
            return message
        status = result.stdout.strip() or result.stderr.strip()
        if result.returncode:
            status = status or "This project is not a Git repository."
        self.output.append_output(f"Source control status:\n{status}")
        return status

    def _update_scene_dirty_state(self, clean: bool) -> None:
        if self.project is None:
            return
        title = f"STAR Studio - {self.project.settings.name}"
        self.setWindowTitle(title if clean else f"* {title}")
        if not clean:
            self.statusBar().showMessage("Scene has unsaved changes")

    def _refresh_after_command(self, _index: int) -> None:
        if self.scene is None:
            return
        self._refresh_timer.start(0)
        if self._undo_stack.isClean():
            self._autosave_timer.stop()
        else:
            self._autosave_timer.start()

    def _refresh_editors(self) -> None:
        if self.scene is None:
            return
        selected_ids = self.scene_tree.selected_object_ids()
        if not selected_ids and hasattr(self, "viewport") and self.viewport.selected_id() is not None:
            selected_ids = [self.viewport.selected_id()]
        selected_ids = [object_id for object_id in selected_ids if object_id in self.scene.objects]
        self.scene_tree.set_scene(self.scene)
        self.scene_tree.select_objects(selected_ids)
        self._syncing_selection = True
        try:
            self.viewport.select(selected_ids[0] if selected_ids else None)
        finally:
            self._syncing_selection = False
        self.inspector.set_scene(self.scene)
        self.inspector.set_selected_many(selected_ids)
        self.viewport.update()

    def _confirm_unsaved_changes(self) -> bool:
        scene_dirty = not self._undo_stack.isClean()
        scripts_dirty = self.script_editor.has_unsaved_files()
        if not scene_dirty and not scripts_dirty:
            return True
        choice = QMessageBox.question(
            self,
            "Unsaved changes",
            "Save scene and script changes before continuing?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if choice == QMessageBox.StandardButton.Save:
            return self.save_all()
        return choice == QMessageBox.StandardButton.Discard

    def _on_scene_selection(self, object_ids: list[str]) -> None:
        primary_id = object_ids[0] if object_ids else None
        self._syncing_selection = True
        try:
            self.viewport.select(primary_id)
        finally:
            self._syncing_selection = False
        self.inspector.set_selected_many(object_ids)
        self.delete_object_action.setEnabled(bool(object_ids))

    def _on_viewport_selection(self, object_id: str | None) -> None:
        if getattr(self, "_syncing_selection", False):
            return
        self.scene_tree.select_object(object_id)
        self.inspector.set_selected(object_id)
        if hasattr(self, "delete_object_action"):
            self.delete_object_action.setEnabled(object_id is not None)

    def create_object(self, parent_id: str | None = None) -> None:
        if self.project is None or self.scene is None:
            self.statusBar().showMessage("Open or create a project first.", 3000)
            return
        try:
            obj = self.scene.add_object(parent_id=parent_id)
            self._undo_stack.push(AddObjectCommand(self.scene, obj))
            self.scene_tree.select_object(obj.id)
            self.viewport.select(obj.id)
            self.statusBar().showMessage(f"Created object '{obj.name}'.", 3000)
        except Exception as exc:
            self.output.append_output(f"Error creating object: {exc}")
            QMessageBox.critical(self, "Could not create object", str(exc))

    def delete_object(self, object_id: str) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None:
            return
        self._undo_stack.push(RemoveObjectCommand(self.scene, obj))
        self.scene_tree.select_object(None)
        self.viewport.select(None)
        self.inspector.set_selected(None)

    def rename_object(self, object_id: str, new_name: str) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None:
            return
        old_name = obj.name
        self._undo_stack.push(RenameObjectCommand(self.scene, object_id, old_name, new_name))
        self.scene_tree.select_object(object_id)

    def set_parent(self, object_id: str, parent_id: str | None) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None or self.scene.has_cycle(object_id, parent_id):
            return
        old_parent = obj.parent_id
        self._undo_stack.push(SetParentCommand(self.scene, object_id, old_parent, parent_id))

    def _toggle_snap(self, enabled: bool) -> None:
        if hasattr(self, "viewport"):
            self.viewport.snap_enabled = bool(enabled)
        for control in (getattr(self, "snap_action", None), getattr(self, "snap_button", None)):
            if control is not None and control.isChecked() != bool(enabled):
                control.blockSignals(True)
                control.setChecked(bool(enabled))
                control.blockSignals(False)

    def _show_command_palette(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("STAR Studio Command Palette")
        dialog.setMinimumWidth(440)
        layout = QVBoxLayout(dialog)
        search = QLineEdit(dialog)
        search.setPlaceholderText("Search commands...")
        results = QListWidget(dialog)
        layout.addWidget(search)
        layout.addWidget(results)

        actions = []
        seen_ids = set()
        for action in self.findChildren(QAction):
            if action is self.command_palette_action or not action.text().strip():
                continue
            if id(action) in seen_ids:
                continue
            seen_ids.add(id(action))
            actions.append(action)

        def update_results(query: str) -> None:
            results.clear()
            terms = query.casefold().split()
            for action in actions:
                label = action.text().replace("&", "")
                shortcut = action.shortcut().toString()
                searchable = f"{label} {shortcut}".casefold()
                if not all(term in searchable for term in terms):
                    continue
                title = f"{label}    {shortcut}" if shortcut else label
                item = QListWidgetItem(title)
                item.setData(Qt.ItemDataRole.UserRole, action)
                if not action.isEnabled():
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                results.addItem(item)
            if results.count():
                results.setCurrentRow(0)

        def trigger_current() -> None:
            item = results.currentItem()
            if item is None:
                return
            action = item.data(Qt.ItemDataRole.UserRole)
            if action is not None and action.isEnabled():
                dialog.accept()
                action.trigger()

        search.textChanged.connect(update_results)
        search.returnPressed.connect(trigger_current)
        results.itemActivated.connect(lambda _item: trigger_current())
        update_results("")
        search.setFocus()
        dialog.exec()

    def add_component(self, object_id: str, type_name: str) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None:
            return
        index = len(obj.components)
        properties = {}
        if type_name == "TileMapComponent":
            properties = {
                "tileset_path": "",
                "tile_width": 16,
                "tile_height": 16,
                "tiles": {},
            }
        self._undo_stack.push(
            AddComponentCommand(self.scene, object_id, index, type_name, properties)
        )
        self.inspector.set_selected(object_id)

    def set_component_property_undo(
        self, object_id: str, index: int, key: str, new_value: object
    ) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None or index < 0 or index >= len(obj.components):
            return
        old_value = obj.components[index].properties.get(key)
        if old_value == new_value:
            return
        self._undo_stack.push(
            SetComponentPropertyCommand(
                self.scene, object_id, index, key, old_value, new_value
            )
        )

    def remove_component(self, object_id: str, index: int) -> None:
        if self.scene is None:
            return
        obj = self.scene.get_object(object_id)
        if obj is None or index < 0 or index >= len(obj.components):
            return
        component = obj.components[index]
        self._undo_stack.push(RemoveComponentCommand(self.scene, object_id, index, component.type, component.properties))
        self.inspector.set_selected(object_id)

    def duplicate_object(self, object_id: str) -> None:
        if self.scene is None:
            return
        original = self.scene.get_object(object_id)
        if original is None:
            return
        from copy import deepcopy
        import uuid

        duplicate = deepcopy(original)
        duplicate.id = uuid.uuid4().hex
        duplicate.name = self.scene.unique_name(f"{original.name} Copy")
        self.scene.objects[duplicate.id] = duplicate
        self._undo_stack.push(AddObjectCommand(self.scene, duplicate))
        self.scene_tree.select_object(duplicate.id)
        self.viewport.select(duplicate.id)

    def set_gizmo_mode(self, mode: str) -> None:
        self.viewport.set_gizmo_mode(mode)
        self.gizmo_move_action.setChecked(mode == GIZMO_MOVE)
        self.gizmo_rotate_action.setChecked(mode == GIZMO_ROTATE)
        self.gizmo_scale_action.setChecked(mode == GIZMO_SCALE)

    def _toggle_viewport_grid(self, checked: bool | None = None) -> None:
        viewport = getattr(self, "viewport", None)
        if viewport is None:
            return
        if checked is None:
            visible = viewport.toggle_grid()
        else:
            visible = bool(checked)
            viewport.grid_visible = visible
            viewport.update()

    def _reset_viewport_camera(self) -> None:
        viewport = getattr(self, "viewport", None)
        if viewport is not None:
            viewport.reset_camera()

    def _frame_selected(self) -> None:
        if self.viewport is not None:
            self.viewport.frame_selected()

    def _frame_all(self) -> None:
        if self.viewport is not None:
            self.viewport.frame_all()

    def set_transform_position(self, object_id: str, old_value: list[float], new_value: list[float]) -> None:
        if self.scene is not None:
            self._undo_stack.push(
                SetTransformCommand(self.scene, object_id, "position", tuple(old_value), tuple(new_value))
            )

    def set_transform_scale(self, object_id: str, old_value: list[float], new_value: list[float]) -> None:
        if self.scene is not None:
            self._undo_stack.push(
                SetTransformCommand(self.scene, object_id, "scale", tuple(old_value), tuple(new_value))
            )

    def set_transform_for_objects(self, object_ids: list[str], field: str, new_value: object) -> None:
        if self.scene is None:
            return
        commands = []
        for object_id in dict.fromkeys(object_ids):
            obj = self.scene.get_object(object_id)
            if obj is None:
                continue
            current = getattr(obj.transform, field, None)
            if current is None:
                continue
            old_value = tuple(current) if isinstance(current, list) else current
            next_value = tuple(new_value) if isinstance(new_value, (list, tuple)) else new_value
            if old_value != next_value:
                commands.append(
                    SetTransformCommand(self.scene, object_id, field, old_value, next_value)
                )
        if commands:
            self._undo_stack.beginMacro(f"Set {field} on {len(commands)} objects")
            for command in commands:
                self._undo_stack.push(command)
            self._undo_stack.endMacro()

    def set_rotation_undo(self, object_id: str, old_value: float, new_value: float) -> None:
        if self.scene is not None:
            self._undo_stack.push(
                SetTransformCommand(self.scene, object_id, "rotation", old_value, new_value)
            )

    def set_property_undo(self, object_id: str, field: str, old_value: object, new_value: object) -> None:
        if self.scene is not None:
            obj = self.scene.get_object(object_id)
            if obj is None:
                return
            current_value = getattr(obj, field, None)
            if current_value == new_value:
                return
            self._undo_stack.push(
                SetPropertyCommand(self.scene, object_id, field, current_value, new_value)
            )

    def set_property_for_objects(self, object_ids: list[str], field: str, new_value: object) -> None:
        if self.scene is None:
            return
        commands = []
        for object_id in dict.fromkeys(object_ids):
            obj = self.scene.get_object(object_id)
            if obj is None:
                continue
            current_value = getattr(obj, field, None)
            if current_value != new_value:
                commands.append(
                    SetPropertyCommand(self.scene, object_id, field, current_value, new_value)
                )
        if commands:
            self._undo_stack.beginMacro(f"Set {field} on {len(commands)} objects")
            for command in commands:
                self._undo_stack.push(command)
            self._undo_stack.endMacro()

    def play_project(self) -> None:
        if self.project is None:
            QMessageBox.information(self, "No project", "Open or create a project first.")
            return
        if not self.save_all():
            return
        self.output.append_output("Starting project...")
        try:
            self._runtime = RuntimeService(self.project)
            self._runtime.state_changed.connect(self._on_runtime_state)
            self._runtime.error_occurred.connect(
                lambda message: self.output.append_output(f"Runtime error: {message}")
            )
            self._runtime.error_occurred.connect(
                lambda message: self.debugger.append_error(message)
            )
            self._runtime.profiler_updated.connect(self._on_profiler_update)
            self._runtime.start()
            self._playing = True
            self._paused = False
            self.play_action.setEnabled(False)
            self.pause_action.setEnabled(True)
            self.resume_action.setEnabled(False)
            self.output.append_output("Project running.")
        except Exception as exc:
            self.output.append_output(f"Error: {exc}")

    def _on_runtime_state(self, state: str) -> None:
        running = state == "playing"
        paused = state == "paused"
        if hasattr(self, "play_action"):
            self.play_action.setEnabled(state == "stopped")
        if hasattr(self, "pause_action"):
            self.pause_action.setEnabled(running)
        if hasattr(self, "resume_action"):
            self.resume_action.setEnabled(paused)
        self.statusBar().showMessage(f"Runtime {state}")

    def _on_profiler_update(self, snapshot) -> None:
        if hasattr(self, "profiler"):
            stats = snapshot.statistics() if hasattr(snapshot, "statistics") else None
            memory = snapshot.memory_snapshot() if hasattr(snapshot, "memory_snapshot") else None
            self.profiler.set_metrics(stats, memory)

    def pause_project(self) -> None:
        if self._runtime is None:
            return
        self._runtime.pause()
        self._paused = True
        self.pause_action.setEnabled(False)
        self.resume_action.setEnabled(True)
        self.output.append_output("Project paused.")

    def resume_project(self) -> None:
        if self._runtime is None:
            return
        self._runtime.resume()
        self._paused = False
        self.pause_action.setEnabled(True)
        self.resume_action.setEnabled(False)
        self.output.append_output("Project resumed.")

    def stop_project(self) -> None:
        runtime = self._runtime
        self._runtime = None
        self._playing = False
        self._paused = False
        if hasattr(self, "play_action"):
            self.play_action.setEnabled(True)
        if hasattr(self, "pause_action"):
            self.pause_action.setEnabled(False)
        if hasattr(self, "resume_action"):
            self.resume_action.setEnabled(False)
        if runtime is not None:
            runtime.stop()
            self.output.append_output("Runtime stopped.")
        if hasattr(self, "profiler"):
            self.profiler.clear()

    def close_project(self) -> None:
        if not self._confirm_unsaved_changes():
            return
        self.stop_project()
        self.project = None
        self.scene = None
        self.scene_tree.project = None
        self.scene_tree.set_scene(None)
        self.inspector.set_scene(None)
        self.viewport.scene = None
        self.viewport.select(None)
        self._undo_stack.clear()
        self._undo_stack.setClean()
        self.filesystem.load_project(None)
        self.viewport_title.setText("2D Viewport")
        if hasattr(self, "editor_stack"):
            self.editor_stack.setCurrentWidget(self.welcome)
        self.statusBar().showMessage("No project open")
        self.setWindowTitle("⭐ STAR Studio")
        self.save_action.setEnabled(False)
        self.save_scene_action.setEnabled(False)
        self.close_project_action.setEnabled(False)
        for action in (
            self.project_settings_action,
            self.build_profiles_action,
            self.build_project_action,
            self.asset_bundle_action,
            self.source_control_action,
            self.project_backup_action,
        ):
            action.setEnabled(False)
        self.create_object_action.setEnabled(False)
        self.delete_object_action.setEnabled(False)
        self.play_action.setEnabled(False)
        self.pause_action.setEnabled(False)
        self.resume_action.setEnabled(False)
        self.stop_action.setEnabled(False)
        self.create_obj_toolbar_action.setEnabled(False)
        self._set_beginner_layout()

    def _set_beginner_layout(self) -> None:
        for title in ("Scene Tree", "Inspector", "Project and Output"):
            dock = self._docks.get(title)
            if dock is not None:
                dock.setVisible(self.project is not None)
        if hasattr(self, "advanced_panels_action"):
            self.advanced_panels_action.setChecked(self.project is not None)

    def _set_welcome_layout(self) -> None:
        for dock in self._docks.values():
            dock.hide()
        if hasattr(self, "advanced_panels_action"):
            self.advanced_panels_action.setChecked(False)

    def _set_advanced_panels(self, checked: bool) -> None:
        dock = self._docks.get("Project and Output")
        if dock is not None:
            dock.setVisible(bool(checked))

    def _delete_selected_viewport_object(self) -> None:
        if self.viewport is not None and self.viewport.selected_id() is not None:
            self.delete_object(self.viewport.selected_id())

    def reset_workspace(self) -> None:
        settings = QSettings()
        settings.remove("workspace/layout")
        settings.remove("workspace/geometry")
        settings.remove("workspace/layout_version")
        scene_dock = self._docks["Scene Tree"]
        inspector_dock = self._docks["Inspector"]
        project_dock = self._docks["Project and Output"]
        self.addDockWidget(Qt.LeftDockWidgetArea, scene_dock)
        self.addDockWidget(Qt.RightDockWidgetArea, inspector_dock)
        self.addDockWidget(Qt.BottomDockWidgetArea, project_dock)
        self.resizeDocks([scene_dock, inspector_dock], [220, 270], Qt.Horizontal)
        self.resizeDocks([project_dock], [150], Qt.Vertical)
        self._set_beginner_layout()
        self.statusBar().showMessage("Workspace reset", 3000)

    def open_documentation(self) -> None:
        import os
        from pathlib import Path
        candidates = [
            Path(__file__).resolve().parents[2] / "docs" / "site" / "index.html",
            Path(__file__).resolve().parents[2] / "docs" / "index.md",
        ]
        target = next((path for path in candidates if path.exists()), None)
        if target is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About STAR Technologies",
            "STAR Studio 1.1.0\n2D game development tools for STAR Language and Python.",
        )

    def restart_project(self) -> None:
        self.stop_project()
        self.play_project()

    def closeEvent(self, event) -> None:
        if not self._confirm_unsaved_changes():
            event.ignore()
            return
        self.stop_project()
        settings = QSettings()
        settings.setValue("workspace/layout", self.saveState())
        settings.setValue("workspace/geometry", self.saveGeometry())
        settings.setValue("workspace/layout_version", 2)
        super().closeEvent(event)

    def _restore_layout(self) -> None:
        settings = QSettings()
        geometry = settings.value("workspace/geometry")
        layout = (
            settings.value("workspace/layout")
            if str(settings.value("workspace/layout_version", "")) == "2"
            else None
        )
        if geometry is not None:
            self.restoreGeometry(geometry)
        if layout is not None:
            self.restoreState(layout)
