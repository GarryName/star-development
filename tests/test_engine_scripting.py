import os
from pathlib import Path
import tempfile
import unittest
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Engine, ScriptComponent, ScriptError
from star_engine.errors import EngineError
from star_engine.graphics.sprite import SpriteComponent
from star_engine.graphics.animation_component import AnimationComponent
from star_engine.graphics.particles import ParticleSystem
from star_engine.physics.colliders import BoxCollider
from star_engine.physics.rigid_body import RigidBody2D
from star_engine.cli import main as engine_main


class EngineScriptingTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name)
        (self.project_root / "assets").mkdir()
        (self.project_root / "scripts").mkdir()
        self.engine = Engine(project_root=self.project_root)
        self.output = []
        self.engine.scripting.output = self.output.append
        self.scene = self.engine.scene_manager.create_scene("test")

    def tearDown(self):
        self.engine.close()
        self.temp_dir.cleanup()

    def write_script(self, name: str, source: str) -> Path:
        path = self.project_root / "scripts" / name
        path.write_text(source, encoding="utf-8")
        return path

    def test_manager_loads_and_caches_parsed_star_programs(self):
        path = self.write_script("sample.st", 'show "loaded"\n')
        first = self.engine.scripting.compile(path.relative_to(self.project_root))
        second = self.engine.scripting.compile(path.relative_to(self.project_root))
        self.assertIs(first, second)
        self.assertEqual(self.engine.scripting.cached_script_count, 1)
        runtime = self.engine.scripting.load("scripts/sample.st")
        self.assertEqual(self.output, ["loaded"])
        runtime.close()

    def test_script_paths_are_confined_and_require_star_extension(self):
        with self.assertRaisesRegex(ScriptError, "Absolute"):
            self.engine.scripting.resolve_script_path(self.project_root / "scripts" / "sample.st")
        with self.assertRaisesRegex(ScriptError, "escapes"):
            self.engine.scripting.resolve_script_path("../outside.st")
        with self.assertRaisesRegex(ScriptError, "extension"):
            self.engine.scripting.resolve_script_path("scripts/sample.py")
        with self.assertRaisesRegex(ScriptError, "does not exist"):
            self.engine.scripting.resolve_script_path("scripts/missing.st")

    def test_script_component_runs_lifecycle_and_engine_transform_api(self):
        self.write_script(
            "move.st",
            "use host game as game\n"
            "use host transform as transform\n"
            "create action on_create\n"
            "remember actor as game.self()\n"
            "do transform.set_position(actor, 10, 20)\n"
            "end\n"
            "create action on_start\n"
            'show "started"\n'
            "end\n"
            "create action on_update(delta_time)\n"
            "do transform.move(game.self(), delta_time * 10, 0)\n"
            "end\n"
            "create action on_destroy\n"
            'show "destroyed"\n'
            "end\n",
        )
        player = self.scene.create_object("player")
        component = player.add_component(ScriptComponent(self.engine.scripting, "scripts/move.st"))
        self.assertEqual(player.transform.position.x, 10)
        self.assertEqual(player.transform.position.y, 20)
        self.engine.scene_manager.load_scene(self.scene)
        self.assertEqual(self.output, ["started"])
        self.scene.update(0.5)
        self.assertEqual(player.transform.position.x, 15)
        self.scene.destroy_object(player)
        self.assertIsNone(component.runtime)
        self.assertEqual(self.output, ["started", "destroyed"])

    def test_game_api_uses_validated_opaque_object_handles(self):
        self.write_script(
            "objects.st",
            "use host game as game\n"
            "use host transform as transform\n"
            "remember actor as game.create_object(\"created\")\n"
            "do transform.set_position(actor, 3, 7)\n"
            "show transform.position(actor)\n"
            "show game.name(actor)\n",
        )
        self.engine.scene_manager.load_scene(self.scene)
        self.engine.scripting.load("scripts/objects.st")
        created = self.scene.get_object("created")
        self.assertIsNotNone(created)
        self.assertEqual(created.transform.position.x, 3)
        self.assertEqual(self.output, [[3.0, 7.0], "created"])

    def test_expired_object_handles_are_rejected_after_destruction(self):
        game_object = self.scene.create_object("temporary")
        handle = self.engine.scripting.handle_for(game_object)
        self.scene.destroy_object(game_object)
        with self.assertRaisesRegex(EngineError, "destroyed"):
            self.engine.scripting.resolve_handle(handle)

    def test_script_runtime_errors_include_script_filename_and_source_location(self):
        self.write_script(
            "bad_handle.st",
            "use host transform as transform\n"
            'do transform.set_position("not-a-handle", 1, 2)\n',
        )
        with self.assertRaisesRegex(ScriptError, r"bad_handle\.st:2:\d+.*set_position.*handle"):
            self.engine.scripting.load("scripts/bad_handle.st")

    def test_syntax_errors_include_script_filename_and_location(self):
        self.write_script("syntax.st", "show )\n")
        with self.assertRaisesRegex(ScriptError, r"syntax\.st:1:"):
            self.engine.scripting.compile("scripts/syntax.st")

    def test_errors_in_imported_module_functions_retain_their_source_file(self):
        self.write_script(
            "broken.st",
            "create action fail\n"
            "show missing_value\n"
            "end\n",
        )
        self.write_script(
            "importer.st",
            'use "broken.st" as broken\n'
            "do broken.fail()\n",
        )
        with self.assertRaisesRegex(ScriptError, r"broken\.st:2:\d+.*action stack: fail"):
            self.engine.scripting.load("scripts/importer.st")

    def test_execution_step_limit_prevents_infinite_script_loops(self):
        self.write_script("loop.st", "repeat while true\nshow 1\nend\n")
        self.engine.scripting.max_steps = 8
        with self.assertRaisesRegex(ScriptError, "Execution limit of 8 steps"):
            self.engine.scripting.load("scripts/loop.st")

    def test_multiple_script_components_have_isolated_interpreter_state(self):
        self.write_script(
            "counter.st",
            "remember counter as 0\n"
            "create action on_update(delta_time)\n"
            "change counter by 1\n"
            "show counter\n"
            "end\n",
        )
        first = self.scene.create_object("first")
        second = self.scene.create_object("second")
        first.add_component(ScriptComponent(self.engine.scripting, "scripts/counter.st"))
        second.add_component(ScriptComponent(self.engine.scripting, "scripts/counter.st"))
        self.engine.scene_manager.load_scene(self.scene)
        self.scene.update(0.1)
        self.assertEqual(self.output, [1, 1])
        self.assertEqual(self.engine.scripting.active_runtime_count, 2)

    def test_star_component_exposes_instance_fields_to_inspector(self):
        self.write_script(
            "patrol.st",
            "remember speed as 5.0\n"
            'remember label as "Patrol"\n'
            "remember enabled as true\n"
            'remember settings as {"nested": [1]}\n'
            "create action on_update(delta_time)\n"
            "change speed by delta_time\n"
            "end\n",
        )
        first = self.scene.create_object("first")
        second = self.scene.create_object("second")
        first_component = first.add_component(
            ScriptComponent(self.engine.scripting, "scripts/patrol.st")
        )
        second_component = second.add_component(
            ScriptComponent(self.engine.scripting, "scripts/patrol.st")
        )

        self.assertEqual(
            first_component.editable_fields,
            {
                "speed": 5.0,
                "label": "Patrol",
                "enabled": True,
                "settings": {"nested": [1]},
            },
        )
        first_component.set_editable_field("speed", 8)
        first_component.set_editable_field("label", "Guard")
        exposed_settings = first_component.editable_fields["settings"]
        exposed_settings["nested"].append(2)
        first_component.runtime.invoke("on_update", 0.5)

        self.assertEqual(first_component.editable_fields["speed"], 8.5)
        self.assertEqual(first_component.editable_fields["settings"], {"nested": [1]})
        self.assertEqual(second_component.editable_fields["speed"], 5.0)
        self.assertEqual(second_component.editable_fields["label"], "Patrol")

    def test_star_component_inspector_rejects_unsafe_or_mistyped_fields(self):
        self.write_script("fields.st", 'remember count as 1\nremember title as "hello"\n')
        component = self.scene.create_object("object").add_component(
            ScriptComponent(self.engine.scripting, "scripts/fields.st")
        )

        with self.assertRaisesRegex(ScriptError, "value type must remain integer"):
            component.set_editable_field("count", "one")
        with self.assertRaisesRegex(ScriptError, "not a public STAR variable"):
            component.set_editable_field("missing", 1)
        with self.assertRaisesRegex(ScriptError, "not a public STAR variable"):
            component.set_editable_field("on_create", 1)
        with self.assertRaisesRegex(ScriptError, "Values must be"):
            component.set_editable_field("title", object())
        with self.assertRaisesRegex(TypeError, "variable name must be a non-empty string"):
            component.set_editable_field([], 1)
        self.assertEqual(component.editable_fields, {"count": 1, "title": "hello"})

    def test_script_manager_shutdown_runs_destroy_and_rejects_reuse(self):
        self.write_script("shutdown.st", 'create action on_destroy\nshow "closed"\nend\n')
        self.scene.create_object("object").add_component(
            ScriptComponent(self.engine.scripting, "scripts/shutdown.st")
        )
        self.engine.scripting.close()
        self.assertEqual(self.output, ["closed"])
        self.assertTrue(self.engine.scripting.closed)
        with self.assertRaisesRegex(EngineError, "closed"):
            self.engine.scripting.load("scripts/shutdown.st")

    def test_manager_shutdown_rejects_runtime_creation_from_destroy_callbacks(self):
        self.write_script("child.st", 'show "child"\n')
        self.write_script(
            "reentrant.st",
            "use host game as game\n"
            "create action on_destroy\n"
            'do game.add_script(game.self(), "scripts/child.st")\n'
            "end\n",
        )
        player = self.scene.create_object("player")
        player.add_component(ScriptComponent(self.engine.scripting, "scripts/reentrant.st"))
        with self.assertRaisesRegex(ScriptError, "shutting down"):
            self.engine.scripting.close()
        self.assertTrue(self.engine.scripting.closed)
        self.assertEqual(self.engine.scripting.active_runtime_count, 0)

    def test_scripts_can_create_scenes_objects_and_attach_scripts_from_star(self):
        self.write_script(
            "child.st",
            "use host game as game\n"
            "create action on_create\n"
            "show game.name(game.self())\n"
            "end\n",
        )
        self.write_script(
            "bootstrap.st",
            "use host game as game\n"
            "use host scene as scene\n"
            'do scene.create("play")\n'
            'remember hero as game.create_object("hero", "play")\n'
            'do game.add_script(hero, "scripts/child.st")\n'
            'do scene.switch("play")\n',
        )
        self.scene.create_object("bootstrap").add_component(
            ScriptComponent(self.engine.scripting, "scripts/bootstrap.st")
        )
        self.engine.scene_manager.load_scene(self.scene)
        self.engine.scripting.flush_scene_transitions()
        play = self.engine.scene_manager.active_scene
        self.assertEqual(play.name, "play")
        self.assertIsNotNone(play.get_object("hero"))
        self.assertEqual(self.output, ["hero"])

    def test_scripts_can_call_another_scripts_star_action(self):
        self.write_script(
            "receiver.st",
            "create action add(value)\n"
            "return value + 1\n"
            "end\n",
        )
        self.write_script(
            "caller.st",
            "use host game as game\n"
            "use host scene as scene\n"
            "remember receiver as game.create_object(\"receiver\")\n"
            'do game.add_script(receiver, "scripts/receiver.st")\n'
            "show game.call(receiver, \"add\", [4])\n",
        )
        self.scene.create_object("caller").add_component(
            ScriptComponent(self.engine.scripting, "scripts/caller.st")
        )
        self.assertEqual(self.output, [5])

    def test_script_reload_reparses_and_reinitializes_runtime_state(self):
        path = self.write_script(
            "reload.st",
            "use host game as game\n"
            "use host transform as transform\n"
            "create action on_create\n"
            "do transform.set_position(game.self(), 1, 2)\n"
            "end\n",
        )
        player = self.scene.create_object("player")
        component = player.add_component(ScriptComponent(self.engine.scripting, "scripts/reload.st"))
        self.assertEqual(player.transform.position.x, 1)
        path.write_text(
            "use host game as game\n"
            "use host transform as transform\n"
            "create action on_create\n"
            "do transform.set_position(game.self(), 8, 9)\n"
            "end\n",
            encoding="utf-8",
        )
        component.reload()
        self.assertEqual(player.transform.position.x, 8)
        self.assertEqual(player.transform.position.y, 9)

    def test_engine_cli_runs_a_star_script_entry_point(self):
        main = self.project_root / "main.st"
        main.write_text('show "CLI STAR runtime"\n', encoding="utf-8")
        self.assertEqual(
            engine_main(["run", str(main), "--max-frames", "1"]),
            0,
        )

    def test_star_adventure_project_runs_headlessly_through_the_cli(self):
        project = Path(__file__).resolve().parents[1] / "examples" / "star_adventure"
        self.assertEqual(
            engine_main(["run", str(project / "main.st"), "--max-frames", "3"]),
            0,
        )

    def test_graphics_camera_and_scene_bindings_use_engine_objects(self):
        image = pygame.Surface((16, 8), pygame.SRCALPHA)
        pygame.image.save(image, self.project_root / "assets" / "sheet.png")
        self.write_script(
            "visuals.st",
            "use host game as game\n"
            "use host graphics as graphics\n"
            "use host camera as camera\n"
            "use host scene as scene\n"
            "remember actor as game.self()\n"
            'do graphics.set_sprite(actor, "sheet.png")\n'
            "do scene.create_layer(\"foreground\", 3)\n"
            'do graphics.set_layer(actor, "foreground")\n'
            "do graphics.set_opacity(actor, 0.5)\n"
            "do graphics.set_tint(actor, [100, 120, 140])\n"
            "do graphics.add_animation(actor, \"walk\", \"sheet.png\", 8, 8, [0, 1], 0.1, true)\n"
            "do graphics.play_animation(actor, \"walk\")\n"
            "do camera.set_zoom(2)\n"
            "do camera.follow(actor)\n"
            'do scene.create("next")\n'
            'do scene.switch("next")\n',
        )
        player = self.scene.create_object("player")
        player.add_component(ScriptComponent(self.engine.scripting, "scripts/visuals.st"))
        sprite = player.get_component(SpriteComponent)
        animation = player.get_component(AnimationComponent)
        self.assertIsNotNone(sprite)
        self.assertEqual(sprite.opacity, 0.5)
        self.assertEqual(sprite.tint, (100, 120, 140))
        self.assertIsNotNone(animation)
        self.engine.scene_manager.load_scene(self.scene)
        self.engine.scripting.flush_scene_transitions()
        self.assertEqual(self.engine.scene_manager.active_scene.name, "next")
        self.assertEqual(self.scene.get_layer("foreground").order, 3)

    def test_input_bindings_read_real_frame_input_state(self):
        self.engine.input.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, repeat=False)
        )
        self.engine.input.process_event(
            pygame.event.Event(pygame.MOUSEMOTION, pos=(12, 34), rel=(3, 4), buttons=(0, 0, 0))
        )
        self.write_script(
            "input.st",
            "use host input as input\n"
            "show input.is_key_down(\"a\")\n"
            "show input.was_key_pressed(\"a\")\n"
            "show input.mouse_position()\n",
        )
        self.engine.scripting.load("scripts/input.st")
        self.assertEqual(self.output, [True, True, [12, 34]])

    def test_physics_bindings_add_components_and_deliver_fixed_and_collision_callbacks(self):
        self.write_script(
            "physics.st",
            "use host game as game\n"
            "use host physics as physics\n"
            "do physics.add_body(game.self(), \"dynamic\", 1)\n"
            "do physics.add_box_collider(game.self(), 20, 20)\n"
            "create action on_fixed_update(delta_time)\n"
            'show "fixed"\n'
            "end\n"
            "create action on_collision(event)\n"
            "show event.phase\n"
            "end\n",
        )
        player = self.scene.create_object("player")
        obstacle = self.scene.create_object("obstacle")
        obstacle.add_component(RigidBody2D("static"))
        obstacle.add_component(BoxCollider((20, 20)))
        player.add_component(ScriptComponent(self.engine.scripting, "scripts/physics.st"))
        self.engine.scene_manager.load_scene(self.scene)
        self.scene.update(1 / 30)
        self.assertIsNotNone(player.get_component(RigidBody2D))
        self.assertIsNotNone(player.get_component(BoxCollider))
        self.assertIn("fixed", self.output)
        self.assertTrue(any(value in ("collision_begin", "collision_stay") for value in self.output))

    def test_script_reload_refreshes_physics_subscriptions(self):
        script_path = self.write_script(
            "reload_physics.st",
            'create action on_fixed_update(delta_time)\nshow "old"\nend\n',
        )
        world = self.scene.physics_world
        player = self.scene.create_object("player")
        component = player.add_component(
            ScriptComponent(self.engine.scripting, "scripts/reload_physics.st")
        )
        self.engine.scene_manager.load_scene(self.scene)
        self.scene.update(1 / 60)
        self.assertEqual(len(world._fixed_update_subscribers), 1)

        script_path.write_text('create action on_update(delta_time)\nshow "new"\nend\n', encoding="utf-8")
        component.reload()
        self.assertEqual(len(world._fixed_update_subscribers), 0)
        self.assertEqual(self.output, ["old"])

    def test_trigger_callbacks_are_delivered_with_star_safe_event_data(self):
        self.write_script(
            "trigger.st",
            "use host game as game\n"
            "use host physics as physics\n"
            "do physics.add_body(game.self(), \"static\", 0)\n"
            "do physics.add_circle_collider(game.self(), 20, true)\n"
            "create action on_trigger_enter(event)\n"
            "show event.phase\n"
            "show game.name(event.other)\n"
            "end\n"
            "create action on_trigger_exit(event)\n"
            "show event.phase\n"
            "end\n",
        )
        trigger = self.scene.create_object("trigger")
        player = self.scene.create_object("player")
        player.add_component(RigidBody2D("dynamic"))
        player.add_component(BoxCollider((10, 10)))
        trigger.add_component(ScriptComponent(self.engine.scripting, "scripts/trigger.st"))
        self.engine.scene_manager.load_scene(self.scene)
        self.scene.update(1 / 30)
        player.transform.position = (200, 200)
        self.scene.update(1 / 30)
        self.assertIn("trigger_enter", self.output)
        self.assertIn("trigger_exit", self.output)
        self.assertIn("player", self.output)

    def test_particle_bindings_create_and_control_managed_emitter(self):
        self.write_script(
            "particles.st",
            "use host game as game\n"
            "use host particles as particles\n"
            "remember emitter as particles.create_emitter(game.self(), 10, 20, 0, 1, [255, 200, 100], 5)\n"
            "do particles.start(emitter)\n"
            "show particles.burst(emitter, 3)\n",
        )
        particle_object = self.scene.create_object("particles")
        particle_object.add_component(ScriptComponent(self.engine.scripting, "scripts/particles.st"))
        system = particle_object.get_component(ParticleSystem)
        self.assertIsNotNone(system)
        self.assertEqual(system.particle_count, 3)
        self.assertEqual(self.output, [3])

    def test_audio_bindings_call_the_existing_audio_manager(self):
        with wave.open(str(self.project_root / "assets" / "tone.wav"), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(22050)
            stream.writeframes(b"\x00\x00" * 2205)
        self.write_script(
            "audio.st",
            "use host audio as audio\n"
            'show audio.play_sound("tone.wav")\n'
            'do audio.stop_sound("tone.wav")\n'
            "do audio.set_sound_volume(0.5)\n"
            "show audio.create_group(\"effects\")\n"
            'do audio.set_group_volume("effects", 0.75)\n',
        )
        self.engine.scripting.load("scripts/audio.st")
        self.assertEqual(self.output, [True, "effects"])

    def test_graphics_overlay_commands_are_rendered_in_screen_space(self):
        self.write_script(
            "overlay.st",
            "use host graphics as graphics\n"
            'do graphics.draw_rectangle(0, 0, 40, 20, [0, 0, 0, 180])\n'
            'do graphics.draw_text("STAR", 2, 2, 12, [255, 255, 255])\n',
        )
        self.engine.scripting.load("scripts/overlay.st")
        self.engine.renderer.clear((0, 0, 0))
        self.engine.scripting.render_overlay(self.engine.renderer)
        self.assertEqual(self.engine.scripting._text_renderer.cached_font_count, 1)


if __name__ == "__main__":
    unittest.main()
