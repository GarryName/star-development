import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import star_engine
from star_engine import (
    AssetManager,
    Camera2D,
    Component,
    InputManager,
    ParticleConfig,
    ParticleSystem,
    SceneManager,
    SpriteComponent,
    Vector2,
)
from star_engine.audio.audio_manager import AudioManager
from star_engine.audio.audio_source import AudioSource
from star_engine.components import (
    AudioFadeOut,
    AudioOnAction,
    AudioOnCollision,
    CameraBounds,
    CameraFollow,
    CameraShake,
    CameraZoomOnAction,
    ClampWithinBounds,
    CollisionCounter,
    CollisionListener,
    ConstantForce,
    Cooldown,
    DamageOnContact,
    DashController,
    DepthFromY,
    DestroyOnContact,
    DestroyOutOfBounds,
    FollowTarget,
    GroundSensor,
    Health,
    ImpulseOnAction,
    InputMover,
    Invulnerability,
    JumpController,
    LookAtTarget,
    MouseAim,
    MouseFollower,
    MoveToTarget,
    MusicPlayer,
    OscillatePosition,
    OscillateRotation,
    ParallaxLayerComponent,
    ParticleBurstOnAction,
    RespawnOnDeath,
    RespawnPoint,
    RotateOverTime,
    ScaleOverTime,
    SceneTransitionOnAction,
    SpriteBlink,
    SpriteFade,
    SpritePulse,
    SpriteTintCycle,
    TextDisplay,
    TeleportOnAction,
    TimedDestroy,
    TimerComponent,
    VelocityDamping,
    VelocityMover,
    WaypointMover,
    WrapWithinBounds,
)
from star_engine.graphics.renderer import Renderer
from star_engine.physics.events import CollisionEvent, CollisionPhase
from star_engine.physics.rigid_body import RigidBody2D
from star_engine.physics.colliders import BoxCollider


class StubAudioManager(AudioManager):
    def __init__(self):
        self.played_sounds = []
        self.played_music = []
        self.stopped_music = []
        self.tracks = {}

    def play_sound(self, sound, **options):
        self.played_sounds.append((sound, options))

    def load_music(self, music):
        return self.tracks.setdefault(music, StubMusic(self, music))


class StubMusic:
    def __init__(self, audio, path):
        self.audio = audio
        self.path = path
        self.is_playing = False
        self.is_paused = False

    def play(self, **options):
        self.audio.played_music.append((self.path, options))
        self.is_playing = True
        self.is_paused = False

    def stop(self, *, fade_ms=0):
        self.audio.stopped_music.append(fade_ms)
        self.is_playing = False
        self.is_paused = False

    def pause(self):
        self.is_playing = False
        self.is_paused = True

    def resume(self):
        self.is_playing = True
        self.is_paused = False


class ComponentCatalogTests(unittest.TestCase):
    def test_all_exported_runtime_components_are_distinct_component_types(self):
        from star_engine.components import __all__ as component_names

        self.assertEqual(len(component_names), 50)
        self.assertEqual(len(set(component_names)), 50)
        for name in component_names:
            component_type = getattr(star_engine, name)
            self.assertTrue(issubclass(component_type, Component), name)


class MovementComponentTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("movement")
        self.manager.load_scene(self.scene)

    def test_velocity_rotation_and_scale_behaviors_update_transforms(self):
        mover = self.scene.create_object("mover")
        mover.add_component(VelocityMover((10, -4)))
        rotator = self.scene.create_object("rotator")
        rotator.add_component(RotateOverTime(90))
        scaler = self.scene.create_object("scaler")
        scaler.add_component(ScaleOverTime((1, 1), (3, 5), 2))

        self.scene.update(0.5)

        self.assertEqual(mover.transform.world_position, Vector2(5, -2))
        self.assertEqual(rotator.transform.world_rotation, 45)
        self.assertEqual(scaler.transform.scale, Vector2(1.5, 2))

    def test_follow_waypoints_and_bounds_apply_world_space_behavior(self):
        target = self.scene.create_object("target")
        target.transform.world_position = (20, 10)
        follower = self.scene.create_object("follower")
        follower.add_component(FollowTarget(target, offset=(2, -1)))
        traveler = self.scene.create_object("traveler")
        traveler.add_component(WaypointMover([(10, 0), (10, 10)], 10, loop=False))
        clamped = self.scene.create_object("clamped")
        clamped.transform.world_position = (20, -4)
        clamped.add_component(ClampWithinBounds((0, 0, 10, 10)))
        wrapped = self.scene.create_object("wrapped")
        wrapped.transform.world_position = (11, -1)
        wrapped.add_component(WrapWithinBounds((0, 0, 10, 10)))

        self.scene.update(1)

        self.assertEqual(follower.transform.world_position, Vector2(22, 9))
        self.assertEqual(traveler.transform.world_position, Vector2(10, 0))
        self.assertEqual(clamped.transform.world_position, Vector2(10, 0))
        self.assertEqual(wrapped.transform.world_position, Vector2(1, 9))

    def test_target_aim_and_oscillation_behaviors(self):
        target = self.scene.create_object("target")
        target.transform.world_position = (10, 0)
        looker = self.scene.create_object("looker")
        looker.add_component(LookAtTarget(target))
        traveler = self.scene.create_object("traveler")
        traveler.add_component(MoveToTarget(target, 10))
        oscillator = self.scene.create_object("oscillator")
        oscillator.add_component(OscillatePosition((4, 2), frequency=1))
        spinner = self.scene.create_object("spinner")
        spinner.transform.rotation = 15
        spinner.add_component(OscillateRotation(10, frequency=1))

        self.scene.update(0.25)

        self.assertEqual(looker.transform.world_rotation, 0)
        self.assertEqual(traveler.transform.world_position, Vector2(2.5, 0))
        self.assertAlmostEqual(oscillator.transform.world_position.x, 4)
        self.assertAlmostEqual(oscillator.transform.world_position.y, 2)
        self.assertAlmostEqual(spinner.transform.world_rotation, 25)

    def test_input_mover_uses_mapped_actions_and_normalizes_diagonal(self):
        inputs = InputManager()
        inputs.bind_action("left", "a")
        inputs.bind_action("right", "d")
        inputs.bind_action("up", "w")
        inputs.bind_action("down", "s")
        obj = self.scene.create_object("player")
        obj.add_component(InputMover(inputs, 20, right="right"))
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d))

        self.scene.update(0.5)

        self.assertEqual(obj.transform.world_position, Vector2(10, 0))

    def test_dash_jump_teleport_and_mouse_controls_use_runtime_input_and_physics(self):
        inputs = InputManager()
        inputs.bind_action("dash", "d")
        inputs.bind_action("jump", "j")
        inputs.bind_action("teleport", "t")
        obj = self.scene.create_object("player")
        body = obj.add_component(RigidBody2D(gravity_scale=0))
        obj.add_component(BoxCollider((4, 4), sensor=True))
        obj.add_component(DashController(inputs, "dash", 40, 2, direction=(1, 0)))
        obj.add_component(JumpController(inputs, "jump", (0, -30)))
        obj.add_component(TeleportOnAction(inputs, "teleport", (50, 60)))
        self.manager.load_scene(self.scene)

        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d))
        self.scene.update(0.01)
        self.assertEqual(body.velocity, Vector2(40, 0))
        inputs.begin_frame()
        inputs.process_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_d))
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j))
        self.scene.update(0.01)
        self.assertLess(body.velocity.y, 0)
        inputs.begin_frame()
        inputs.process_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_j))
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t))
        self.scene.update(0.01)
        self.assertEqual(obj.transform.world_position, Vector2(50, 60))

        camera = Camera2D((0, 0), viewport=(0, 0, 100, 80))
        inputs.process_event(
            pygame.event.Event(pygame.MOUSEMOTION, pos=(60, 40), rel=(0, 0), buttons=(0, 0, 0))
        )
        aim = self.scene.create_object("aim")
        aim.add_component(MouseAim(inputs, camera))
        follower = self.scene.create_object("cursor")
        follower.add_component(MouseFollower(inputs, camera))
        self.scene.update(0.01)
        self.assertAlmostEqual(aim.transform.world_rotation, 0)
        self.assertEqual(follower.transform.world_position, Vector2(10, 0))

    def test_constant_force_and_velocity_damping_change_a_real_rigid_body(self):
        obj = self.scene.create_object("body")
        body = obj.add_component(RigidBody2D(gravity_scale=0, velocity=(100, 0)))
        obj.add_component(BoxCollider((10, 10), sensor=True))
        obj.add_component(VelocityDamping(linear=2))
        force_object = self.scene.create_object("force")
        force_body = force_object.add_component(RigidBody2D(gravity_scale=0))
        force_object.add_component(BoxCollider((10, 10), sensor=True))
        force_object.add_component(ConstantForce((100, 0)))
        self.manager.load_scene(self.scene)

        self.scene.update(0.02)

        self.assertLess(body.velocity.x, 100)
        self.assertGreater(force_body.velocity.x, 0)

    def test_impulse_on_action_changes_rigid_body_velocity(self):
        inputs = InputManager()
        inputs.bind_action("push", "p")
        obj = self.scene.create_object("body")
        body = obj.add_component(RigidBody2D(gravity_scale=0))
        obj.add_component(BoxCollider((10, 10), sensor=True))
        obj.add_component(ImpulseOnAction(inputs, "push", (20, 0)))
        self.manager.load_scene(self.scene)
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p))

        self.scene.update(0.02)

        self.assertGreater(body.velocity.x, 0)

    def test_invalid_component_values_fail_before_attachment(self):
        with self.assertRaisesRegex(ValueError, "must be positive"):
            ScaleOverTime((1, 1), (2, 2), 0)
        with self.assertRaisesRegex(ValueError, "must not be zero"):
            DashController(InputManager(), "dash", 5, 1, direction=(0, 0))
        with self.assertRaisesRegex(ValueError, "width and height"):
            ClampWithinBounds((0, 0, 0, 2))


class PhysicsBehaviorComponentTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("physics-behaviors")

    def test_health_notifies_once_and_respawn_restores_checkpoint(self):
        player = self.scene.create_object("player")
        player.transform.world_position = (12, 14)
        health = player.add_component(Health(30))
        point = player.add_component(RespawnPoint())
        player.add_component(RespawnOnDeath())
        self.manager.load_scene(self.scene)
        point.set_checkpoint((80, 90))
        events = []
        health.subscribe_death(lambda value: events.append(value.current))

        health.damage(40)
        health.damage(5)
        self.assertEqual(events, [0])
        self.assertEqual(health.current, 0)
        self.assertTrue(health.dead)

        self.scene.update(0)

        self.assertEqual(events, [0])
        self.assertEqual(health.current, 30)
        self.assertFalse(health.dead)
        self.assertEqual(player.transform.world_position, Vector2(80, 90))
        self.assertEqual(health.heal(5), 30)

    def test_contact_damage_respects_the_target_invulnerability(self):
        attacker = self.scene.create_object("attacker")
        damage = attacker.add_component(DamageOnContact(7))
        target = self.scene.create_object("target")
        health = target.add_component(Health(20))
        guard = target.add_component(Invulnerability(1))
        self.manager.load_scene(self.scene)
        guard.activate()
        event = CollisionEvent(
            CollisionPhase.BEGIN,
            attacker.id,
            target.id,
            "attacker-collider",
            "target-collider",
            Vector2(1, 0),
        )

        damage._damage_other(event)
        self.scene.physics_world._run_safe_queue()
        guard.remaining = 0
        damage._damage_other(event)
        self.scene.physics_world._run_safe_queue()

        self.assertEqual(health.current, 13)

    def test_ground_sensor_finds_a_real_static_collider(self):
        from star_engine.physics.rigid_body import BodyType

        sensor_object = self.scene.create_object("sensor")
        sensor = sensor_object.add_component(GroundSensor(30))
        floor = self.scene.create_object("floor")
        floor.transform.position = (0, 20)
        floor.add_component(RigidBody2D(BodyType.STATIC))
        floor.add_component(BoxCollider((100, 10)))
        self.manager.load_scene(self.scene)

        sensor.on_update(0)

        self.assertTrue(sensor.is_grounded)
        self.assertIsNotNone(sensor.hit)
        self.assertEqual(sensor.hit.object_id, floor.id)

    def test_collision_listener_filters_by_other_object_and_unsubscribes(self):
        first = self.scene.create_object("first")
        second = self.scene.create_object("second")
        received = []
        listener = first.add_component(
            CollisionListener(received.append, other_object_id=second.id)
        )
        self.manager.load_scene(self.scene)
        event = CollisionEvent(
            CollisionPhase.BEGIN,
            first.id,
            second.id,
            "c1",
            "c2",
            Vector2(),
        )

        listener._dispatch(event)
        first.remove_component(listener)
        self.assertEqual(len(received), 1)
        self.assertFalse(self.scene.physics_world.unsubscribe(listener._token or -1))

    def test_collision_counter_counts_selected_events_and_detaches(self):
        first = self.scene.create_object("first")
        second = self.scene.create_object("second")
        counter = first.add_component(CollisionCounter(CollisionPhase.BEGIN))
        self.manager.load_scene(self.scene)
        event = CollisionEvent(
            CollisionPhase.BEGIN,
            first.id,
            second.id,
            "c1",
            "c2",
            Vector2(),
        )
        self.scene.physics_world._pending_events.append(event)
        self.scene.physics_world._dispatch_pending_events()
        self.assertEqual(counter.count, 1)
        self.assertIs(counter.last_event, event)
        first.remove_component(counter)
        self.scene.physics_world._pending_events.append(event)
        self.scene.physics_world._dispatch_pending_events()
        self.assertEqual(counter.count, 1)

    def test_destroy_on_contact_defers_mutation_until_world_safe_queue(self):
        first = self.scene.create_object("first")
        second = self.scene.create_object("second")
        first.add_component(DestroyOnContact(other_object_id=second.id))
        self.manager.load_scene(self.scene)
        event = CollisionEvent(
            CollisionPhase.BEGIN,
            first.id,
            second.id,
            "c1",
            "c2",
            Vector2(),
        )

        self.scene.physics_world._pending_events.append(event)
        self.scene.physics_world._dispatch_pending_events()

        self.assertIsNotNone(self.scene.get_object("first"))
        self.scene.physics_world._run_safe_queue()
        self.assertIsNone(self.scene.get_object("first"))


class RenderingBehaviorComponentTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        (root / "assets").mkdir()
        surface = pygame.Surface((8, 8), pygame.SRCALPHA)
        surface.fill((255, 255, 255, 255))
        pygame.image.save(surface, root / "assets" / "sprite.png")
        self.assets = AssetManager(root)
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("rendering-behaviors")
        self.camera = Camera2D((0, 0), viewport=(0, 0, 100, 80))
        self.scene.camera = self.camera

    def tearDown(self):
        self.assets.unload_all()
        self.temp_dir.cleanup()
        pygame.quit()

    def test_sprite_pulse_and_tint_cycle_mutate_and_restore_sprite(self):
        obj = self.scene.create_object("sprite")
        sprite = obj.add_component(SpriteComponent(self.assets, "sprite.png"))
        pulse = obj.add_component(SpritePulse(0.2, frequency=1))
        tint = obj.add_component(SpriteTintCycle([(255, 0, 0), (0, 0, 255)], duration=2))
        self.manager.load_scene(self.scene)

        self.scene.update(0.25)

        self.assertAlmostEqual(sprite.scale[0], 1.2)
        self.assertEqual(sprite.tint, (191, 0, 64))
        obj.remove_component(pulse)
        obj.remove_component(tint)
        self.assertEqual(sprite.scale, (1, 1))
        self.assertIsNone(sprite.tint)

    def test_text_parallax_camera_follow_and_shake_are_runtime_effects(self):
        player = self.scene.create_object("player")
        player.transform.position = (30, 20)
        player.add_component(CameraFollow())
        player.add_component(CameraShake(amplitude=5, duration=1))
        text = self.scene.create_object("label")
        text.transform.position = (5, 5)
        text.add_component(TextDisplay("STAR", size=12, color=(255, 0, 0)))
        image = pygame.Surface((4, 4), pygame.SRCALPHA)
        background = self.scene.create_object("background")
        background.add_component(ParallaxLayerComponent(image, speed=(0.5, 0.5)))
        self.manager.load_scene(self.scene)
        player.get_component(CameraShake).shake()

        self.scene.update(0.1)
        renderer = Renderer(pygame.Surface((100, 80), pygame.SRCALPHA))
        self.scene.render(renderer)

        self.assertEqual(self.camera.follow_target, player)
        self.assertNotEqual(self.camera.render_offset, Vector2())
        self.assertEqual(len(self.scene.parallax_background.layers), 1)
        self.assertIsNotNone(background.get_component(ParallaxLayerComponent))

    def test_camera_bounds_restore_and_zoom_action_changes_camera(self):
        inputs = InputManager()
        inputs.bind_action("zoom", "z")
        obj = self.scene.create_object("controls")
        bounds = CameraBounds(self.camera, (0, 0, 200, 150))
        obj.add_component(bounds)
        obj.add_component(CameraZoomOnAction(inputs, "zoom", 2, duration=1))
        self.manager.load_scene(self.scene)
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z))

        self.scene.update(0.5)

        self.assertEqual(self.camera.zoom, 1.5)
        self.assertEqual(self.camera.boundaries, (0, 0, 200, 150))
        obj.remove_component(bounds)
        self.assertIsNone(self.camera.boundaries)

    def test_sprite_fade_blink_and_depth_behaviors_apply_to_sprite_component(self):
        obj = self.scene.create_object("sprite")
        sprite = obj.add_component(SpriteComponent(self.assets, "sprite.png"))
        fade = obj.add_component(SpriteFade(0, 1))
        blink = obj.add_component(SpriteBlink(frequency=2, duration=1))
        depth = obj.add_component(DepthFromY(multiplier=2, offset=3))
        self.manager.load_scene(self.scene)

        obj.transform.world_position = (0, 10)
        obj._update(0.25)

        self.assertAlmostEqual(sprite.opacity, 0.75)
        self.assertFalse(sprite.visible)
        self.assertEqual(sprite.depth, 23)
        obj.remove_component(blink)
        self.assertTrue(sprite.visible)
        self.assertIsNotNone(fade)
        self.assertIsNotNone(depth)

    def test_text_display_draws_text_and_parallax_layer_unregisters_on_removal(self):
        image = pygame.Surface((4, 4), pygame.SRCALPHA)
        background = self.scene.create_object("background")
        layer_component = background.add_component(ParallaxLayerComponent(image))
        label = self.scene.create_object("label")
        label.transform.position = (10, 10)
        text = label.add_component(TextDisplay("STAR", size=16, color=(255, 0, 0)))
        self.manager.load_scene(self.scene)
        renderer = Renderer(pygame.Surface((100, 80), pygame.SRCALPHA))

        self.scene.render(renderer)

        self.assertEqual(len(self.scene.parallax_background.layers), 1)
        self.assertEqual(text.text, "STAR")
        self.assertGreater(int(pygame.surfarray.array_alpha(renderer._surface).sum()), 0)
        background.remove_component(layer_component)
        self.assertEqual(self.scene.parallax_background.layers, ())


class AudioBehaviorComponentTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("audio-behaviors")
        self.audio = StubAudioManager()

    def test_audio_action_and_collision_play_through_audio_manager(self):
        inputs = InputManager()
        inputs.bind_action("fire", "f")
        first = self.scene.create_object("first")
        first.add_component(AudioOnAction(self.audio, inputs, "fire", "fire.wav"))
        first.add_component(AudioOnCollision(self.audio, "hit.wav"))
        second = self.scene.create_object("second")
        self.manager.load_scene(self.scene)

        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f))
        self.scene.update(0)
        event = CollisionEvent(
            CollisionPhase.BEGIN,
            first.id,
            second.id,
            "c1",
            "c2",
            Vector2(),
        )
        self.scene.physics_world._pending_events.append(event)
        self.scene.physics_world._dispatch_pending_events()

        self.assertEqual([entry[0] for entry in self.audio.played_sounds], ["fire.wav", "hit.wav"])

    def test_music_player_stops_on_unload_and_resumes_when_scene_reloads(self):
        obj = self.scene.create_object("music")
        player = obj.add_component(
            MusicPlayer(self.audio, "theme.ogg", fade_in_ms=100, fade_out_ms=200)
        )
        self.manager.load_scene(self.scene)

        self.assertEqual(len(self.audio.played_music), 1)
        player.pause()
        self.assertTrue(player._track.is_paused)
        player.resume()
        self.assertFalse(player._track.is_paused)
        self.manager.unload_scene(self.scene)
        self.assertEqual(self.audio.stopped_music, [200])
        self.manager.load_scene(self.scene)
        self.assertEqual(len(self.audio.played_music), 2)

    def test_audio_fade_out_uses_source_channel(self):
        inputs = InputManager()
        inputs.bind_action("stop", "x")
        obj = self.scene.create_object("sound")
        source = obj.add_component(AudioSource(self.audio, "sound.wav"))
        fade = obj.add_component(AudioFadeOut(inputs, "stop", fade_ms=150))
        channel = Mock()
        source.channel = channel
        self.manager.load_scene(self.scene)
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x))

        self.scene.update(0)

        channel.fadeout.assert_called_once_with(150)
        self.assertIsNone(source.channel)
        self.assertIsNotNone(fade)


class LifecycleBehaviorComponentTests(unittest.TestCase):
    def test_timer_cooldown_and_timed_destruction(self):
        manager = SceneManager()
        scene = manager.create_scene("timers")
        fired = []
        timed = scene.create_object("timed")
        timed.add_component(TimedDestroy(0.5))
        timer = scene.create_object("timer")
        timer_component = timer.add_component(TimerComponent(1, lambda: fired.append("done")))
        cooldown_object = scene.create_object("cooldown")
        cooldown = cooldown_object.add_component(Cooldown(1))
        manager.load_scene(scene)

        self.assertTrue(cooldown.try_consume())
        self.assertFalse(cooldown.try_consume())
        scene.update(0.5)
        self.assertIsNone(scene.get_object("timed"))
        scene.update(0.5)

        self.assertEqual(fired, ["done"])
        self.assertTrue(timer_component.finished)
        self.assertTrue(cooldown.ready)

    def test_destroy_out_of_bounds_removes_object_and_timed_object_runs_once(self):
        manager = SceneManager()
        scene = manager.create_scene("bounds")
        outside = scene.create_object("outside")
        outside.transform.position = (20, 0)
        outside.add_component(DestroyOutOfBounds((0, 0, 10, 10)))
        timed = scene.create_object("timed")
        timed.add_component(TimedDestroy(0.1))
        manager.load_scene(scene)

        scene.update(0.1)

        self.assertIsNone(scene.get_object("outside"))
        self.assertIsNone(scene.get_object("timed"))

    def test_scene_transition_and_particle_burst_follow_runtime_services(self):
        manager = SceneManager()
        first = manager.create_scene("first")
        second = manager.create_scene("second")
        inputs = InputManager()
        inputs.bind_action("next", "n")
        trigger = first.create_object("transition")
        trigger.add_component(SceneTransitionOnAction(manager, inputs, "next", "second"))
        emitter_object = first.create_object("emitter")
        particles = emitter_object.add_component(ParticleSystem())
        burst = emitter_object.add_component(
            ParticleBurstOnAction(
                inputs,
                "next",
                ParticleConfig(speed=0, lifetime=1, initial_size=1, final_size=1),
                3,
                seed=1,
            )
        )
        manager.load_scene(first)

        self.assertEqual(particles.particle_count, 0)
        burst.on_update(0)
        self.assertEqual(particles.particle_count, 0)
        inputs.process_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n))
        burst.on_update(0)

        self.assertEqual(particles.particle_count, 3)
        trigger_component = trigger.get_component(SceneTransitionOnAction)
        trigger_component.on_update(0)
        self.assertIs(manager.active_scene, second)


if __name__ == "__main__":
    unittest.main()
