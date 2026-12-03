import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import (
    Component,
    Engine,
    EngineSettings,
    GameObject,
    Scene,
    SceneManager,
    Transform,
    Vector2,
)
from star_engine.errors import EngineError


class LifecycleComponent(Component):
    def __init__(self, events, label="component"):
        super().__init__()
        self.events = events
        self.label = label

    def on_create(self):
        self.events.append((self.label, "create", self.game_object.name))

    def on_start(self):
        self.events.append((self.label, "start", self.game_object.name))

    def on_update(self, delta_time):
        self.events.append((self.label, "update", delta_time))

    def on_render(self, renderer):
        self.events.append((self.label, "render", renderer.size))

    def on_destroy(self):
        self.events.append((self.label, "destroy", self.game_object.name))


class MultipleComponent(LifecycleComponent):
    allow_multiple = True


class LifecycleScene(Scene):
    def __init__(self, name, events):
        super().__init__(name)
        self.events = events

    def on_load(self):
        self.events.append((self.name, "load"))

    def on_unload(self):
        self.events.append((self.name, "unload"))

    def on_update(self, delta_time):
        self.events.append((self.name, "update", delta_time))

    def on_render(self, renderer):
        self.events.append((self.name, "render"))


class SceneManagerTests(unittest.TestCase):
    def test_create_switch_unload_and_reject_invalid_scene_transitions(self):
        events = []
        manager = SceneManager()
        first = LifecycleScene("first", events)
        second = LifecycleScene("second", events)
        manager.add_scene(first)
        manager.add_scene(second)

        self.assertIs(manager.load_scene("first"), first)
        self.assertIs(manager.active_scene, first)
        self.assertIs(manager.load_scene(first), first)
        manager.load_scene("second")
        self.assertIs(manager.active_scene, second)
        manager.unload_scene("second")
        self.assertIsNone(manager.active_scene)
        self.assertEqual(
            events,
            [
                ("first", "load"),
                ("first", "unload"),
                ("second", "load"),
                ("second", "unload"),
            ],
        )
        with self.assertRaisesRegex(EngineError, "Unknown scene"):
            manager.load_scene("missing")
        with self.assertRaisesRegex(EngineError, "not registered"):
            manager.load_scene(Scene("foreign"))

    def test_manager_prevents_nested_scene_transitions(self):
        class ReentrantScene(Scene):
            def on_load(self):
                manager.load_scene("other")

        manager = SceneManager()
        first = ReentrantScene("first")
        manager.add_scene(first)
        manager.create_scene("other")
        with self.assertRaisesRegex(EngineError, "cannot be nested"):
            manager.load_scene(first)
        self.assertIsNone(manager.active_scene)
        self.assertFalse(first.loaded)

    def test_duplicate_scene_names_and_registration_are_rejected(self):
        manager = SceneManager()
        manager.create_scene("menu")
        with self.assertRaisesRegex(EngineError, "already exists"):
            manager.create_scene("menu")
        with self.assertRaisesRegex(EngineError, "already registered"):
            manager.add_scene(manager.get_scene("menu"))

    def test_remove_scene_destroys_its_game_objects(self):
        manager = SceneManager()
        scene = manager.create_scene("level")
        game_object = scene.create_object("player")
        manager.remove_scene(scene)
        self.assertIsNone(manager.get_scene("level"))
        self.assertTrue(game_object.destroyed)
        self.assertIsNone(game_object.scene)

    def test_unloading_preserves_objects_and_component_start_state(self):
        events = []
        manager = SceneManager()
        scene = manager.create_scene("level")
        obj = scene.create_object("player")
        obj.add_component(LifecycleComponent(events))
        manager.load_scene(scene)
        manager.unload_scene(scene)
        self.assertFalse(scene.loaded)
        self.assertIs(scene.get_object("player"), obj)
        self.assertFalse(obj.destroyed)
        manager.load_scene(scene)
        self.assertEqual(
            [event[1] for event in events if event[0] == "component"],
            ["create", "start"],
        )


class GameObjectTests(unittest.TestCase):
    def test_creation_ids_names_and_lookup(self):
        scene = Scene("level")
        first = scene.create_object("player")
        second = scene.create_object()
        third = scene.create_object()
        self.assertNotEqual(first.id, second.id)
        self.assertEqual((second.name, third.name), ("GameObject", "GameObject (2)"))
        self.assertIs(scene.get_object(first.id), first)
        self.assertIs(scene.get_object("player"), first)
        self.assertEqual(scene.find_objects("GameObject"), (second,))
        with self.assertRaisesRegex(EngineError, "already exists"):
            scene.create_object("player")
        with self.assertRaises(AttributeError):
            first.name = "renamed"

    def test_object_destruction_unregisters_and_runs_component_cleanup(self):
        events = []
        scene = Scene("level")
        game_object = scene.create_object("player")
        component = game_object.add_component(LifecycleComponent(events))
        self.assertIs(game_object.get_component(LifecycleComponent), component)
        self.assertEqual(events, [("component", "create", "player")])
        game_object.destroy()
        self.assertTrue(game_object.destroyed)
        self.assertIsNone(scene.get_object("player"))
        self.assertIsNone(game_object.scene)
        self.assertEqual(events[-1], ("component", "destroy", "player"))
        game_object.destroy()
        with self.assertRaisesRegex(EngineError, "destroyed"):
            game_object.add_component(LifecycleComponent(events))

    def test_activation_gates_updates_and_component_start_is_once(self):
        events = []
        manager = SceneManager()
        scene = manager.create_scene("level")
        obj = scene.create_object("player", active=False)
        component = obj.add_component(LifecycleComponent(events))
        manager.load_scene(scene)
        manager.update(0.25)
        self.assertEqual(events, [("component", "create", "player")])

        obj.active = True
        manager.update(0.5)
        manager.update(0.75)
        self.assertEqual(
            events,
            [
                ("component", "create", "player"),
                ("component", "start", "player"),
                ("component", "update", 0.5),
                ("component", "update", 0.75),
            ],
        )
        component.enabled = False
        manager.update(1.0)
        self.assertNotIn(("component", "update", 1.0), events)
        with self.assertRaises(AttributeError):
            obj.transform = Transform()

    def test_component_add_remove_duplicate_policy_and_transform_protection(self):
        events = []
        obj = GameObject("entity")
        component = obj.add_component(LifecycleComponent(events))
        with self.assertRaisesRegex(EngineError, "more than once"):
            obj.add_component(LifecycleComponent(events))
        with self.assertRaisesRegex(EngineError, "already have a Transform"):
            obj.add_component(obj.transform)
        first = obj.add_component(MultipleComponent(events, "first"))
        second = obj.add_component(MultipleComponent(events, "second"))
        self.assertEqual(obj.get_components(MultipleComponent), (first, second))
        obj.remove_component(component)
        self.assertIs(obj.get_component(LifecycleComponent), first)
        self.assertEqual(events[-1], ("component", "destroy", "entity"))
        with self.assertRaisesRegex(EngineError, "Transform"):
            obj.remove_component(obj.transform)

    def test_parenting_preserves_world_transform_and_rejects_cycles(self):
        scene = Scene("level")
        parent = scene.create_object("parent")
        child = scene.create_object("child")
        parent.transform.position = (10, 5)
        parent.transform.rotation = 90
        parent.transform.scale = (2, 2)
        child.transform.position = (4, 6)
        child.transform.rotation = 20
        before_position = child.transform.world_position
        before_rotation = child.transform.world_rotation

        child.set_parent(parent)
        self.assertIs(child.parent, parent)
        self.assertEqual(parent.children, (child,))
        self.assertAlmostEqual(child.transform.world_position.x, before_position.x)
        self.assertAlmostEqual(child.transform.world_position.y, before_position.y)
        self.assertAlmostEqual(child.transform.world_rotation, before_rotation)
        with self.assertRaisesRegex(EngineError, "circular hierarchy"):
            parent.set_parent(child)
        child.transform.translate(1, 0)
        child.set_parent(None, keep_world=True)
        self.assertIsNone(child.parent)
        self.assertEqual(child.transform.position, child.transform.world_position)

    def test_parenting_rejects_cross_scene_and_zero_scale_preservation(self):
        one = Scene("one")
        two = Scene("two")
        root = one.create_object("root")
        foreign = two.create_object("foreign")
        with self.assertRaisesRegex(EngineError, "same scene"):
            foreign.set_parent(root)
        root.transform.scale = (0, 1)
        with self.assertRaisesRegex(EngineError, "zero scale"):
            foreign_parent = one.create_object("child")
            foreign_parent.set_parent(root)

    def test_world_transform_point_round_trip_and_transform_helpers(self):
        scene = Scene("level")
        parent = scene.create_object("parent")
        child = scene.create_object("child", parent=parent)
        parent.transform.position = (8, -3)
        parent.transform.rotation = 35
        parent.transform.scale = (2, 3)
        child.transform.position = (4, 5)
        child.transform.rotate(10)
        child.transform.scale_by(2, 0.5)
        point = Vector2(2.5, -4)
        world = child.transform.transform_point(point)
        local = child.transform.inverse_transform_point(world)
        self.assertAlmostEqual(local.x, point.x)
        self.assertAlmostEqual(local.y, point.y)
        child.transform.world_position = (1, 2)
        self.assertAlmostEqual(child.transform.world_position.x, 1)
        self.assertAlmostEqual(child.transform.world_position.y, 2)

    def test_parent_destruction_detaches_or_recursively_destroys_children(self):
        scene = Scene("level")
        parent = scene.create_object("parent")
        child = scene.create_object("child", parent=parent)
        child.transform.position = (12, 14)
        parent.destroy()
        self.assertFalse(child.destroyed)
        self.assertIsNone(child.parent)
        self.assertEqual(child.transform.position, Vector2(12, 14))

        root = scene.create_object("root")
        nested = scene.create_object("nested", parent=root)
        leaf = scene.create_object("leaf", parent=nested)
        root.destroy(recursive=True)
        self.assertTrue(nested.destroyed)
        self.assertTrue(leaf.destroyed)
        self.assertEqual(scene.objects, (child,))

    def test_parent_inactive_gates_child_until_reactivated(self):
        events = []
        scene = Scene("level")
        parent = scene.create_object("parent", active=False)
        child = scene.create_object("child", parent=parent)
        child.add_component(LifecycleComponent(events))
        manager = SceneManager()
        manager.add_scene(scene)
        manager.load_scene(scene)
        manager.update(0.1)
        self.assertEqual(events, [("component", "create", "child")])
        parent.active = True
        manager.update(0.2)
        self.assertIn(("component", "start", "child"), events)


class EngineSceneIntegrationTests(unittest.TestCase):
    def test_engine_updates_renders_and_unloads_active_scene(self):
        events = []
        with Engine(EngineSettings(width=100, height=80)) as engine:
            scene = LifecycleScene("game", events)
            engine.scene_manager.add_scene(scene)
            obj = scene.create_object("player")
            obj.add_component(LifecycleComponent(events))
            engine.scene_manager.load_scene(scene)

            engine.run(max_frames=1)

        self.assertTrue(any(event[0:2] == ("game", "update") for event in events))
        self.assertIn(("component", "render", (100, 80)), events)
        self.assertIn(("game", "unload"), events)
        self.assertIsNone(engine.scene_manager.active_scene)
        self.assertFalse(pygame.display.get_init())

    def test_scene_update_and_render_only_active_scene(self):
        events = []
        manager = SceneManager()
        first = LifecycleScene("first", events)
        second = LifecycleScene("second", events)
        manager.add_scene(first)
        manager.add_scene(second)
        manager.load_scene(first)
        manager.update(0.1)
        manager.load_scene(second)
        manager.update(0.2)
        self.assertEqual(
            [event for event in events if len(event) == 3 and event[1] == "update"],
            [("first", "update", 0.1), ("second", "update", 0.2)],
        )

    def test_transition_during_update_stops_remaining_old_scene_callbacks(self):
        events = []
        manager = SceneManager()
        first = manager.create_scene("first")
        second = manager.create_scene("second")

        class SwitchScene(Component):
            def on_update(self, delta_time):
                events.append("switch")
                manager.load_scene(second)

        class MustNotUpdate(Component):
            def on_update(self, delta_time):
                events.append("stale")

        first.create_object("switcher").add_component(SwitchScene())
        first.create_object("later").add_component(MustNotUpdate())
        manager.load_scene(first)
        manager.update(0.1)
        self.assertEqual(events, ["switch"])
        self.assertIs(manager.active_scene, second)

if __name__ == "__main__":
    unittest.main()
