import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from star_engine import (
    BodyType,
    BoxCollider,
    CircleCollider,
    CollisionFilter,
    CollisionPhase,
    Component,
    PhysicsDebugRenderer,
    PhysicsUnits,
    PolygonCollider,
    RigidBody2D,
    SceneManager,
    SegmentCollider,
    Vector2,
)
from star_engine.errors import EngineError


class PhysicsArchitectureTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("physics")

    def test_world_is_lazy_scene_owned_and_independent(self):
        self.assertFalse(self.scene.has_physics_world)
        first_world = self.scene.physics_world
        other = self.manager.create_scene("other")
        self.assertIsNot(first_world, other.physics_world)
        self.assertIs(self.scene.physics_world, first_world)
        self.assertEqual(first_world.gravity, Vector2(0, 980))

    def test_static_dynamic_and_kinematic_bodies_register_and_remove(self):
        bodies = []
        for name, kind in (
            ("static", BodyType.STATIC),
            ("dynamic", BodyType.DYNAMIC),
            ("kinematic", BodyType.KINEMATIC),
        ):
            obj = self.scene.create_object(name)
            body = obj.add_component(RigidBody2D(kind))
            obj.add_component(BoxCollider((20, 10)))
            bodies.append((obj, body))

        self.manager.load_scene(self.scene)
        world = self.scene.physics_world
        self.assertEqual(world.body_count, 3)
        self.assertEqual(len(world._space.bodies), 3)

        bodies[1][0].remove_component(bodies[1][1])
        self.assertEqual(world.body_count, 2)
        self.assertEqual(len(world._space.bodies), 2)
        with self.assertRaises(EngineError):
            _ = bodies[1][1].world

    def test_colliders_build_shapes_for_all_supported_geometry(self):
        definitions = (
            ("box", BoxCollider((20, 10), offset=(2, 1), rotation=15)),
            ("circle", CircleCollider(8, offset=(1, 2))),
            ("segment", SegmentCollider((-10, 0), (10, 0), radius=1)),
            ("polygon", PolygonCollider([(-8, -8), (8, -8), (0, 8)])),
        )
        for name, collider in definitions:
            obj = self.scene.create_object(name)
            obj.add_component(RigidBody2D(BodyType.STATIC))
            obj.add_component(collider)
        self.manager.load_scene(self.scene)
        self.assertEqual(len(self.scene.physics_world._shape_colliders), 4)
        self.assertEqual(len(self.scene.physics_world._space.shapes), 4)

    def test_invalid_body_and_collider_parameters_are_rejected(self):
        for args in (
            ({"mass": 0},),
            ({"body_type": "unknown"},),
            ({"gravity_scale": float("inf")},),
            ({"velocity": (0, float("nan"))},),
        ):
            with self.subTest(args=args), self.assertRaises((TypeError, ValueError)):
                RigidBody2D(**args[0])

        with self.assertRaises(ValueError):
            BoxCollider((0, 10))
        with self.assertRaises(ValueError):
            CircleCollider(0)
        with self.assertRaises(ValueError):
            SegmentCollider((1, 1), (1, 1))
        with self.assertRaises(ValueError):
            PolygonCollider([(0, 0), (1, 1)])
        with self.assertRaises(ValueError):
            CircleCollider(2, restitution=1.1)

    def test_collider_requires_rigid_body_in_a_loaded_scene(self):
        obj = self.scene.create_object("orphan")
        self.manager.load_scene(self.scene)
        with self.assertRaisesRegex(EngineError, "must be attached"):
            obj.add_component(CircleCollider(5))
        self.assertEqual(len(obj.get_components(CircleCollider)), 0)

    def test_scene_unload_removes_bodies_and_reload_restores_them(self):
        obj = self.scene.create_object("body")
        body = obj.add_component(RigidBody2D())
        obj.add_component(CircleCollider(10))
        world = self.scene.physics_world
        self.manager.load_scene(self.scene)
        self.assertEqual(world.body_count, 1)

        self.manager.unload_scene(self.scene)
        self.assertEqual(world.body_count, 0)
        self.assertEqual(len(world._space.bodies), 0)
        self.manager.load_scene(self.scene)
        self.assertEqual(world.body_count, 1)
        self.assertIs(body.world, world)

    def test_scene_removal_disposes_world_and_body_components(self):
        obj = self.scene.create_object("body")
        body = obj.add_component(RigidBody2D())
        obj.add_component(BoxCollider())
        self.manager.load_scene(self.scene)
        world = self.scene.physics_world
        self.manager.remove_scene(self.scene)
        self.assertTrue(obj.destroyed)
        self.assertTrue(world._disposed)
        with self.assertRaises(EngineError):
            world.update(1 / 60)
        with self.assertRaises(EngineError):
            _ = body.world

    def test_body_component_destruction_unregisters_shapes(self):
        obj = self.scene.create_object("body")
        body = obj.add_component(RigidBody2D())
        collider = obj.add_component(BoxCollider((30, 20)))
        self.manager.load_scene(self.scene)
        world = self.scene.physics_world
        obj.remove_component(body)
        self.assertEqual(world.body_count, 0)
        self.assertEqual(len(world._space.shapes), 0)
        self.assertIsNone(collider._shape)

    def test_coordinate_conversion_uses_y_down_pixels_and_clockwise_angles(self):
        units = PhysicsUnits(50)
        self.assertEqual(units.to_physics_position((100, 25)), (2, -0.5))
        self.assertEqual(units.to_engine_position((2, -0.5)), Vector2(100, 25))
        self.assertEqual(units.to_engine_vector(units.to_physics_vector((25, -50))), Vector2(25, -50))
        self.assertAlmostEqual(units.to_engine_angle(units.to_physics_angle(90)), 90)
        self.assertEqual(units.to_engine_length(units.to_physics_length(25)), 25)
        with self.assertRaises(ValueError):
            PhysicsUnits(0)

    def test_physics_is_not_imported_by_base_language_package(self):
        import subprocess
        import sys

        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import star_language, star_engine; "
                "assert 'pymunk' not in __import__('sys').modules",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class PhysicsSimulationTests(unittest.TestCase):
    def _loaded_body(self, **body_options):
        manager = SceneManager()
        scene = manager.create_scene("simulation")
        obj = scene.create_object("body")
        body = obj.add_component(RigidBody2D(**body_options))
        manager.load_scene(scene)
        return manager, scene, obj, body

    def test_gravity_and_velocity_use_engine_pixel_units(self):
        manager, scene, _, body = self._loaded_body()
        for _ in range(60):
            manager.update(1 / 60)
        self.assertAlmostEqual(body.position.y, 481.8333333333, delta=0.1)
        self.assertAlmostEqual(body.velocity.y, 980, delta=2)
        self.assertEqual(scene.physics_world.diagnostics.substeps, 1)

    def test_force_and_impulse_have_distinct_time_semantics(self):
        force_manager, _, _, force_body = self._loaded_body(gravity_scale=0)
        impulse_manager, _, _, impulse_body = self._loaded_body(gravity_scale=0)
        force_body.apply_force((0, 1000))
        impulse_body.apply_impulse((0, 1000))
        force_manager.update(1 / 60)
        impulse_manager.update(1 / 60)
        self.assertAlmostEqual(force_body.velocity.y, 1000 / 60, delta=0.1)
        self.assertAlmostEqual(impulse_body.velocity.y, 1000, delta=0.1)

    def test_force_acceleration_respects_mass_and_static_bodies_reject_force(self):
        manager, scene, _, light = self._loaded_body(mass=1, gravity_scale=0)
        heavy_object = scene.create_object("heavy")
        heavy = heavy_object.add_component(RigidBody2D(mass=4, gravity_scale=0))
        light.apply_force((100, 0))
        heavy.apply_force((100, 0))
        manager.update(1 / 60)
        self.assertGreater(light.velocity.x, heavy.velocity.x * 3.9)
        fixed_object = scene.create_object("fixed")
        fixed = fixed_object.add_component(RigidBody2D(BodyType.STATIC))
        with self.assertRaises(EngineError):
            fixed.apply_impulse((1, 0))

    def test_impulse_updates_velocity_immediately_and_wakes_body(self):
        _, _, _, body = self._loaded_body(gravity_scale=0)
        body.sleep()
        self.assertTrue(body.sleeping)
        body.apply_impulse((200, -50))
        self.assertFalse(body.sleeping)
        self.assertAlmostEqual(body.velocity.x, 200, delta=0.1)
        self.assertAlmostEqual(body.velocity.y, -50, delta=0.1)

    def test_fixed_step_results_are_independent_of_render_frame_rate(self):
        def simulate(frame_delta, frames):
            manager, _, _, body = self._loaded_body()
            for _ in range(frames):
                manager.update(frame_delta)
            return body.position, body.velocity

        at_30 = simulate(1 / 30, 30)
        at_60 = simulate(1 / 60, 60)
        at_120 = simulate(1 / 120, 120)
        for result in (at_30, at_120):
            self.assertAlmostEqual(result[0].y, at_60[0].y, delta=1e-6)
            self.assertAlmostEqual(result[1].y, at_60[1].y, delta=1e-6)

    def test_accumulator_substeps_and_spike_protection_are_reported(self):
        _, scene, _, _ = self._loaded_body()
        world = scene.physics_world
        world.max_substeps = 3
        world.max_frame_time = 0.5
        world.update(0.5)
        diagnostics = world.diagnostics
        self.assertEqual(diagnostics.substeps, 3)
        self.assertGreater(diagnostics.dropped_time, 0)
        self.assertLess(diagnostics.accumulator, world.fixed_step)
        self.assertGreaterEqual(diagnostics.update_seconds, 0)
        self.assertEqual(diagnostics.active_bodies, 1)

    def test_transform_teleport_and_render_interpolation_do_not_feedback(self):
        manager, scene, obj, body = self._loaded_body(gravity_scale=0)
        class CapturePosition(Component):
            def __init__(self):
                super().__init__()
                self.position = None

            def on_render(self, renderer):
                self.position = self.game_object.transform.world_position

        capture = obj.add_component(CapturePosition())
        obj.transform.position = (20, 40)
        self.assertEqual(body.position, Vector2(20, 40))
        body.velocity = (0, 120)
        world = scene.physics_world
        world.update(world.fixed_step * 1.5)
        surface = __import__("pygame").Surface((100, 100))
        from star_engine.graphics.renderer import Renderer

        manager.render(Renderer(surface))
        self.assertIsNotNone(capture.position)
        self.assertLess(capture.position.y, body.position.y)
        self.assertAlmostEqual(obj.transform.world_position.y, body.position.y)

    def test_restitution_bounce_and_frictional_contact(self):
        def run_floor(friction, restitution, velocity):
            manager = SceneManager()
            scene = manager.create_scene("floor")
            ground = scene.create_object("ground")
            ground.transform.position = (0, 100)
            ground.add_component(RigidBody2D(BodyType.STATIC))
            ground.add_component(BoxCollider((1000, 20), friction=friction, restitution=restitution))
            ball = scene.create_object("ball")
            ball.transform.position = (0, 0)
            body = ball.add_component(RigidBody2D(velocity=velocity))
            ball.add_component(CircleCollider(10, friction=friction, restitution=restitution))
            manager.load_scene(scene)
            for _ in range(180):
                manager.update(1 / 60)
            return body

        bouncing = run_floor(0, 1, (0, 0))
        self.assertLess(bouncing.position.y, 80)
        self.assertLess(bouncing.velocity.y, 0)
        slick = run_floor(0, 0, (60, 0))
        grippy = run_floor(1, 0, (60, 0))
        self.assertLess(abs(grippy.velocity.x), abs(slick.velocity.x))

    def test_rotation_torque_and_angular_impulse(self):
        _, _, _, body = self._loaded_body(gravity_scale=0)
        body.apply_torque(10000)
        for _ in range(10):
            body.world.update(1 / 60)
        self.assertGreater(body.rotation, 0)
        prior = body.angular_velocity
        body.apply_angular_impulse(1000)
        self.assertGreater(body.angular_velocity, prior)

    def test_deactivated_game_object_is_removed_from_physics_until_reactivated(self):
        manager, scene, obj, body = self._loaded_body()
        world = scene.physics_world
        obj.active = False
        world.update(1 / 60)
        self.assertEqual(world.body_count, 0)
        stopped_at = body.position
        for _ in range(60):
            manager.update(1 / 60)
        self.assertEqual(body.position, stopped_at)
        obj.active = True
        manager.update(1 / 60)
        self.assertEqual(world.body_count, 1)


class PhysicsCollisionTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("collisions")
        self.world = self.scene.physics_world
        self.events = []

    def _overlapping_pair(self, *, sensor=False, filters=None):
        first = self.scene.create_object("first")
        first.transform.position = (0, 0)
        first_body = first.add_component(RigidBody2D(BodyType.STATIC))
        first_collider = first.add_component(
            CircleCollider(20, sensor=sensor, collision_filter=filters or CollisionFilter())
        )
        second = self.scene.create_object("second")
        second.transform.position = (10, 0)
        second_body = second.add_component(RigidBody2D(gravity_scale=0))
        second_collider = second.add_component(
            BoxCollider((20, 20), collision_filter=filters or CollisionFilter())
        )
        self.manager.load_scene(self.scene)
        return first, first_body, first_collider, second, second_body, second_collider

    def test_collision_begin_stay_and_separate_are_unique_and_structured(self):
        first, _, first_collider, second, second_body, second_collider = self._overlapping_pair()
        for phase in (CollisionPhase.BEGIN, CollisionPhase.STAY, CollisionPhase.SEPARATE):
            self.world.subscribe(phase, self.events.append)

        self.manager.update(1 / 60)
        self.manager.update(1 / 60)
        begins = [event for event in self.events if event.phase is CollisionPhase.BEGIN]
        stays = [event for event in self.events if event.phase is CollisionPhase.STAY]
        self.assertEqual(len(begins), 1)
        self.assertEqual(len(stays), 1)
        event = begins[0]
        self.assertEqual({event.object_a_id, event.object_b_id}, {first.id, second.id})
        self.assertEqual({event.collider_a_id, event.collider_b_id}, {first_collider.id, second_collider.id})
        self.assertTrue(event.contact_points)
        self.assertFalse(event.is_sensor)

        second_body.position = (300, 0)
        self.manager.update(1 / 60)
        exits = [event for event in self.events if event.phase is CollisionPhase.SEPARATE]
        self.assertEqual(len(exits), 1)

    def test_sensor_triggers_enter_stay_exit_without_collision_resolution(self):
        first, _, _, second, second_body, _ = self._overlapping_pair(sensor=True)
        for phase in (
            CollisionPhase.TRIGGER_ENTER,
            CollisionPhase.TRIGGER_STAY,
            CollisionPhase.TRIGGER_EXIT,
        ):
            self.world.subscribe(phase, self.events.append)
        initial_y = second_body.position.y

        self.manager.update(1 / 60)
        self.manager.update(1 / 60)
        self.assertEqual(
            [event.phase for event in self.events],
            [CollisionPhase.TRIGGER_ENTER, CollisionPhase.TRIGGER_STAY],
        )
        self.assertTrue(all(event.is_sensor for event in self.events))
        self.assertAlmostEqual(second_body.position.y, initial_y, delta=0.1)

        second_body.position = (300, 0)
        self.manager.update(1 / 60)
        self.assertEqual(self.events[-1].phase, CollisionPhase.TRIGGER_EXIT)
        self.assertNotEqual(first.id, second.id)

    def test_collision_categories_masks_and_groups_filter_contacts(self):
        category_filter = CollisionFilter(categories=1, mask=2)
        first = self.scene.create_object("category-a")
        first.add_component(RigidBody2D(BodyType.STATIC))
        first.add_component(CircleCollider(20, collision_filter=category_filter))
        second = self.scene.create_object("category-b")
        second.add_component(RigidBody2D())
        second.add_component(
            BoxCollider((20, 20), collision_filter=CollisionFilter(categories=2, mask=1))
        )
        self.world.subscribe(CollisionPhase.BEGIN, self.events.append)
        self.manager.load_scene(self.scene)
        self.manager.update(1 / 60)
        self.assertEqual(len(self.events), 1)

        self.events.clear()
        first_collider = first.get_component(CircleCollider)
        second_collider = second.get_component(BoxCollider)
        first_collider.collision_filter = CollisionFilter(categories=1, mask=0)
        second_collider.collision_filter = CollisionFilter(categories=2, mask=1)
        first.get_component(RigidBody2D).position = (500, 0)
        second.get_component(RigidBody2D).position = (500, 0)
        self.manager.update(1 / 60)
        self.assertEqual(self.events, [])

    def test_collision_group_suppresses_pair_even_when_masks_match(self):
        first = self.scene.create_object("group-a")
        first.add_component(RigidBody2D(BodyType.STATIC))
        first.add_component(CircleCollider(20, collision_filter=CollisionFilter(group=7)))
        second = self.scene.create_object("group-b")
        second.add_component(RigidBody2D())
        second.add_component(BoxCollider((20, 20), collision_filter=CollisionFilter(group=7)))
        self.world.subscribe(CollisionPhase.BEGIN, self.events.append)
        self.manager.load_scene(self.scene)
        self.manager.update(1 / 60)
        self.assertEqual(self.events, [])

    def test_queries_return_star_hit_records_and_respect_filters(self):
        first, _, collider, second, _, _ = self._overlapping_pair()
        point_hits = self.world.query_point((0, 0))
        self.assertGreaterEqual(len(point_hits), 1)
        self.assertTrue(all(hit.object_id in (first.id, second.id) for hit in point_hits))
        self.assertIn(collider.id, {hit.collider_id for hit in point_hits})
        self.assertEqual(len(self.world.query_aabb((-25, -25, 50, 50))), 2)
        self.assertEqual(len(self.world.raycast((-50, 0), (50, 0))), 2)
        self.assertEqual(len(self.world.overlap_circle((0, 0), 30)), 2)
        self.assertEqual(len(self.world.overlap_box((0, 0), (60, 60))), 2)
        filtered = self.world.query_point((0, 0), collision_filter=CollisionFilter(mask=0))
        self.assertEqual(filtered, ())
        with self.assertRaises(ValueError):
            self.world.raycast((0, 0), (0, 0))
        with self.assertRaises(ValueError):
            self.world.overlap_circle((0, 0), 0)

    def test_unsubscribe_and_duplicate_begin_event_prevention(self):
        self._overlapping_pair()
        token = self.world.subscribe(CollisionPhase.BEGIN, self.events.append)
        self.manager.update(1 / 60)
        self.assertTrue(self.world.unsubscribe(token))
        self.manager.update(1 / 60)
        self.manager.update(1 / 60)
        self.assertEqual(len(self.events), 1)
        self.assertFalse(self.world.unsubscribe(token))

    def test_destroying_object_during_callback_is_safe(self):
        first, _, _, second, _, _ = self._overlapping_pair()

        class DestroyOnCollision(Component):
            def on_collision_enter(self, event):
                self.game_object.scene.destroy_object(second)

        first.add_component(DestroyOnCollision())
        self.world.subscribe(CollisionPhase.BEGIN, self.events.append)
        self.manager.update(1 / 60)
        self.assertTrue(second.destroyed)
        self.assertEqual(self.world.body_count, 1)
        self.assertEqual(len(self.events), 1)

    def test_scene_transition_from_event_callback_stops_old_world_dispatch(self):
        self._overlapping_pair()
        next_scene = self.manager.create_scene("next")
        callback_events = []

        def transition(event):
            callback_events.append(event)
            self.manager.load_scene(next_scene)

        self.world.subscribe(CollisionPhase.BEGIN, transition)
        self.manager.update(1 / 60)
        self.assertEqual(self.manager.active_scene, next_scene)
        self.assertEqual(len(callback_events), 1)
        self.assertEqual(self.world.body_count, 0)

    def test_debug_render_draws_shapes_without_mutating_renderer_state(self):
        from star_engine.graphics.camera import Camera2D
        from star_engine.graphics.renderer import Renderer

        obj = self.scene.create_object("debug-shape")
        obj.transform.position = (20, 20)
        obj.add_component(RigidBody2D(BodyType.STATIC))
        obj.add_component(BoxCollider((30, 20)))
        self.manager.load_scene(self.scene)
        surface = __import__("pygame").Surface((100, 80), flags=__import__("pygame").SRCALPHA)
        renderer = Renderer(surface)
        camera = Camera2D(viewport=(10, 10, 70, 50))
        with renderer.world(camera):
            previous_clip = surface.get_clip()
            debug = PhysicsDebugRenderer(self.world)
            debug.render(renderer)
            self.assertEqual(surface.get_clip(), previous_clip)
            debug.enabled = False
            debug.render(renderer)
        with self.assertRaises(TypeError):
            PhysicsDebugRenderer(self.world, enabled=1)

    def test_many_sensor_overlaps_and_repeated_create_destroy_remain_consistent(self):
        sensor = self.scene.create_object("sensor")
        sensor.add_component(RigidBody2D(BodyType.STATIC))
        sensor.add_component(CircleCollider(100, sensor=True))
        self.manager.load_scene(self.scene)
        entered = []
        self.world.subscribe(CollisionPhase.TRIGGER_ENTER, entered.append)

        for index in range(100):
            obj = self.scene.create_object(f"overlap-{index}")
            obj.transform.position = ((index % 10) - 5, (index // 10) - 5)
            obj.add_component(RigidBody2D(gravity_scale=0))
            obj.add_component(CircleCollider(2))
        self.manager.update(1 / 60)
        self.assertEqual(len(entered), 100)
        self.assertEqual(self.world.body_count, 101)

        for index in range(100):
            obj = self.scene.get_object(f"overlap-{index}")
            self.scene.destroy_object(obj)
        self.manager.update(1 / 60)
        self.assertEqual(self.world.body_count, 1)
        self.assertEqual(len(self.world._shape_colliders), 1)


class PhysicsStabilityTests(unittest.TestCase):
    def test_long_running_world_remains_finite_and_scene_switch_cleans_resources(self):
        manager = SceneManager()
        first = manager.create_scene("long-run")
        world = first.physics_world
        for index in range(40):
            obj = first.create_object(f"body-{index}")
            obj.transform.position = (index * 24, 0)
            obj.add_component(RigidBody2D())
            obj.add_component(BoxCollider((20, 20)))
        second = manager.create_scene("second")
        manager.load_scene(first)
        for _ in range(600):
            manager.update(1 / 60)
        self.assertEqual(world.body_count, 40)
        for obj in first.objects:
            body = obj.get_component(RigidBody2D)
            self.assertTrue(all(map(__import__("math").isfinite, (body.position.x, body.position.y))))

        manager.load_scene(second)
        self.assertEqual(world.body_count, 0)
        self.assertEqual(len(world._space.shapes), 0)
        manager.load_scene(first)
        self.assertEqual(world.body_count, 40)

    def test_accumulated_time_caps_large_spikes_without_unbounded_catchup(self):
        manager = SceneManager()
        scene = manager.create_scene("spike")
        body_obj = scene.create_object("falling")
        body = body_obj.add_component(RigidBody2D())
        manager.load_scene(scene)
        world = scene.physics_world
        world.max_frame_time = 0.5
        world.max_substeps = 4
        manager.update(5.0)
        self.assertEqual(world.diagnostics.substeps, 4)
        self.assertGreater(world.diagnostics.dropped_time, 4.9)
        self.assertLess(world.accumulator, world.fixed_step)
        self.assertLess(body.position.y, 100)


if __name__ == "__main__":
    unittest.main()
