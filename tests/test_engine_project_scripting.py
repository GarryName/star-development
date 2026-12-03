import os
import tempfile
import unittest
from pathlib import Path
from star_engine.cli import main as engine_main

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from star_engine import Engine
from star_engine.project import GameProject, ProjectService
from star_engine.scripting import ScriptBackendRegistry, PythonScriptBackend, StarScriptBackend
from star_engine.scripting.backend import ScriptContext
from star_engine.scripting.script_component import ScriptComponent


class ProjectAndScriptingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "assets").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_project_create_open_check_and_scene_serialization(self):
        project_root = self.root / "game"
        project = GameProject.create(
            project_root,
            name="Test Game",
            scripting_language="star",
        )
        reopened = GameProject.open(project_root)
        self.assertEqual(reopened.settings.name, "Test Game")
        reopened.save_scene("main", {"name": "main", "objects": [], "camera": None, "layers": ["default"]})
        self.assertEqual(reopened.load_scene("main")["name"], "main")
        self.assertEqual(reopened.check(), [])

    def test_project_clean_removes_build_outputs(self):
        project_root = self.root / "clean_game"
        project = GameProject.create(project_root, name="Clean Game")
        (project_root / "build").mkdir()
        (project_root / "dist").mkdir()
        (project_root / "_star_export.spec").write_text("spec", encoding="utf-8")
        removed = ProjectService().clean(project_root)
        self.assertTrue(any(path.name == "build" for path in removed))
        self.assertTrue(any(path.name == "dist" for path in removed))
        self.assertTrue(any(path.name == "_star_export.spec" for path in removed))

    def test_project_build_spec_collects_project_files_and_excludes_secrets(self):
        project_root = self.root / "export_game"
        project = GameProject.create(project_root, name="Export Game")
        (project_root / "scripts" / "module.st").write_text(
            'create action helper()\nreturn 42\nend\n',
            encoding="utf-8",
        )
        (project_root / "assets").mkdir(exist_ok=True)
        (project_root / "assets" / "player.png").write_bytes(b"PNG")
        (project_root / "tests").mkdir()
        (project_root / "tests" / "ignore.st").write_text("show 1\n", encoding="utf-8")
        (project_root / ".env").write_text("TOKEN=secret", encoding="utf-8")

        ProjectService().build(project_root, output=project_root / "dist")
        spec = (project_root / "_star_export.spec").read_text(encoding="utf-8")
        self.assertIn("scripts/module.st", spec)
        self.assertIn("assets/player.png", spec)
        self.assertNotIn("tests/ignore.st", spec)
        self.assertNotIn(".env", spec)

    def test_python_backend_registry_and_lifecycle(self):
        registry = ScriptBackendRegistry()
        registry.register(PythonScriptBackend())
        registry.register(StarScriptBackend())
        self.assertEqual(registry.extensions(), (".py", ".st"))
        backend = registry.get("scripts/game.py")
        self.assertIsInstance(backend, PythonScriptBackend)

    def test_engine_cli_creates_checks_and_runs_project(self):
        target = self.root / "cli_game"
        self.assertEqual(
            engine_main(["create", "CLI Game", "--path", str(self.root), "--language", "star"]),
            0,
        )
        project_root = self.root / "CLI Game"
        self.assertTrue(project_root.is_dir())
        self.assertEqual(engine_main(["check", str(project_root)]), 0)
        self.assertEqual(engine_main(["run", str(project_root), "--max-frames", "1"]), 0)

    def test_python_script_component_runs_lifecycle(self):
        engine = Engine(project_root=self.root)
        try:
            scripts = self.root / "scripts"
            scripts.mkdir()
            (scripts / "trusted.py").write_text(
                "created = False\n"
                "def on_create():\n"
                "    global created\n"
                "    created = True\n"
                "def on_update(delta_time):\n"
                "    return delta_time\n",
                encoding="utf-8",
            )
            scene = engine.scene_manager.create_scene("python")
            obj = scene.create_object("python-script")
            component = obj.add_component(
                ScriptComponent(engine.scripting, "scripts/trusted.py")
            )
            engine.scene_manager.load_scene(scene)
            scene.update(0.25)
            self.assertTrue(component.runtime.has_action("on_update"))
            self.assertEqual(component.runtime.invoke("on_update", 0.25), 0.25)
        finally:
            engine.close()


if __name__ == "__main__":
    unittest.main()
