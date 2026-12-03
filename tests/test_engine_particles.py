import os
import time
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from star_engine import Camera2D, ParticleConfig, ParticleSystem, SceneManager, Vector2
from star_engine.errors import EngineError
from star_engine.graphics.renderer import Renderer


class ParticleSystemTests(unittest.TestCase):
    def setUp(self):
        self.manager = SceneManager()
        self.scene = self.manager.create_scene("particles")
        self.manager.load_scene(self.scene)
        self.game_object = self.scene.create_object("emitter")
        self.system = self.game_object.add_component(
            ParticleSystem(max_particles=20, max_delta_time=1)
        )

    def test_rate_emission_uses_host_world_position_and_fractional_remainder(self):
        self.game_object.transform.position = (10, 20)
        emitter = self.system.add_emitter(
            ParticleConfig(emission_rate=10, lifetime=2),
            position=(3, 4),
            emitting=True,
        )

        self.system.on_update(0.15)
        self.assertEqual(self.system.particle_count, 1)
        self.assertEqual(self.system.particles[0].position, Vector2(13, 24))
        self.system.on_update(0.15)
        self.assertEqual(self.system.particle_count, 3)
        self.assertEqual(emitter.particle_count, 3)

    def test_emitter_and_system_limits_are_enforced_and_clear_releases_capacity(self):
        config = ParticleConfig(max_particles=2, lifetime=2)
        emitter = self.system.add_emitter(config)
        self.assertEqual(emitter.burst(10), 2)
        self.assertEqual(emitter.particle_count, 2)
        self.assertEqual(emitter.burst(1), 0)

        self.system.clear()
        self.assertEqual(emitter.particle_count, 0)
        self.assertEqual(emitter.burst(2), 2)

        second = self.system.add_emitter(ParticleConfig(max_particles=20))
        self.assertEqual(second.burst(20), 18)
        self.assertEqual(self.system.particle_count, 20)

    def test_burst_particles_move_with_acceleration_and_interpolate_properties(self):
        config = ParticleConfig(
            emission_rate=0,
            direction=0,
            speed=10,
            acceleration=(2, 0),
            lifetime=2,
            initial_size=10,
            final_size=2,
            initial_color=(200, 100, 0, 255),
            final_color=(0, 0, 200, 255),
            initial_alpha=255,
            final_alpha=0,
            rotation=0,
            angular_velocity=90,
        )
        self.assertEqual(self.system.burst(config, 1, seed=2), 1)
        particle = self.system.particles[0]
        self.system.on_update(1)

        self.assertAlmostEqual(particle.position.x, 11)
        self.assertAlmostEqual(particle.velocity.x, 12)
        self.assertAlmostEqual(particle.rotation, 90)
        self.assertEqual(particle.size, 6)
        self.assertEqual(particle.color, (100, 50, 100, 255))
        self.assertEqual(particle.alpha, 128)

    def test_expired_particles_are_removed_and_free_emitter_capacity(self):
        emitter = self.system.add_emitter(ParticleConfig(max_particles=1, lifetime=0.1))
        self.assertEqual(emitter.burst(1), 1)
        self.system.on_update(0.1)
        self.assertEqual(self.system.particle_count, 0)
        self.assertEqual(emitter.particle_count, 0)
        self.assertEqual(emitter.burst(1), 1)

    def test_pause_resume_stop_and_destroy_lifecycle(self):
        emitter = self.system.add_emitter(
            ParticleConfig(emission_rate=10, max_particles=10, lifetime=5),
            emitting=True,
        )
        emitter.pause()
        self.system.on_update(1)
        self.assertEqual(self.system.particle_count, 0)
        emitter.resume()
        self.system.on_update(0.2)
        self.assertEqual(self.system.particle_count, 2)
        emitter.stop()
        self.system.on_update(0.2)
        self.assertEqual(self.system.particle_count, 2)

        emitter.destroy(clear_particles=True)
        self.assertEqual(self.system.particle_count, 0)
        self.assertEqual(self.system.emitters, ())
        with self.assertRaises(EngineError):
            emitter.start()

    def test_system_component_destruction_cleans_emitters_and_particles(self):
        emitter = self.system.add_emitter(ParticleConfig())
        emitter.burst(3)
        self.game_object.remove_component(self.system)
        self.assertEqual(self.system.particle_count, 0)
        self.assertTrue(emitter.destroyed)
        with self.assertRaises(EngineError):
            emitter.resume()

    def test_seeded_variation_is_repeatable(self):
        config = ParticleConfig(
            direction=30,
            direction_variation=45,
            speed=20,
            speed_variation=10,
            lifetime=2,
            lifetime_variation=0.5,
            size_variation=2,
            color_variation=20,
        )
        first = self.system.add_emitter(config, seed=42)
        second_system = ParticleSystem()
        second = second_system.add_emitter(config, seed=42)
        first.burst(4)
        second.burst(4)
        first_values = [
            (p.velocity, p.lifetime, p.initial_size, p.initial_color)
            for p in self.system.particles
        ]
        second_values = [
            (p.velocity, p.lifetime, p.initial_size, p.initial_color)
            for p in second_system.particles
        ]
        self.assertEqual(first_values, second_values)

    def test_invalid_particle_configuration_is_rejected(self):
        for kwargs in (
            {"lifetime": 0},
            {"emission_rate": -1},
            {"max_particles": -1},
            {"initial_alpha": 256},
            {"spawn_area": (-1, 0)},
            {"speed_variation": -1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises((TypeError, ValueError)):
                ParticleConfig(**kwargs)

        emitter = self.system.add_emitter(ParticleConfig())
        with self.assertRaises(ValueError):
            emitter.burst(-1)
        with self.assertRaises(ValueError):
            ParticleSystem(max_particles=-1)

    def test_update_under_particle_load(self):
        system = ParticleSystem(max_particles=3000)
        system.burst(ParticleConfig(max_particles=3000, lifetime=30), 3000, seed=1)
        started = time.perf_counter()
        for _ in range(60):
            system.on_update(1 / 60)
        elapsed = time.perf_counter() - started

        self.assertEqual(system.particle_count, 3000)
        self.assertGreater(elapsed, 0)

    def test_system_caps_large_delta_time(self):
        host = self.scene.create_object("capped-delta")
        system = host.add_component(ParticleSystem(max_particles=5, max_delta_time=0.1))
        emitter = system.add_emitter(
            ParticleConfig(emission_rate=10, speed=100, lifetime=5),
            emitting=True,
        )
        emitter.burst(1)
        system.on_update(1)
        self.assertEqual(system.particle_count, 2)
        self.assertAlmostEqual(system.particles[0].position.y, -10)
        self.assertEqual(emitter.particle_count, 2)


class ParticleRenderingTests(unittest.TestCase):
    def setUp(self):
        self.surface = pygame.Surface((100, 80), pygame.SRCALPHA)
        self.surface.fill((0, 0, 255, 255))
        self.renderer = Renderer(self.surface)

    def test_particles_render_with_opacity_and_reuse_batch_surface(self):
        records = [((30, 30), 12, (255, 0, 0, 255), 0, None, 1)]
        with self.renderer.opacity(0.5):
            self.assertEqual(self.renderer.draw_particles(records), 1)
        pixel = self.surface.get_at((30, 30))
        self.assertGreater(pixel.r, 100)
        self.assertGreater(pixel.b, 100)

        overlay = self.renderer._particle_overlay
        self.renderer.draw_particles(records)
        self.assertIs(self.renderer._particle_overlay, overlay)

    def test_camera_zoom_and_viewport_clip_apply_to_particle_batch(self):
        camera = Camera2D(position=(0, 0), zoom=2, viewport=(10, 10, 40, 40))
        self.surface.fill((0, 0, 0, 255))
        with self.renderer.world(camera):
            self.renderer.draw_particles(
                [
                    ((0, 0), 4, (255, 0, 0, 255), 0, None, 1),
                    ((-20, 0), 4, (0, 255, 0, 255), 0, None, 1),
                ]
            )
        self.assertEqual(self.surface.get_at((30, 30))[:3], (255, 0, 0))
        self.assertEqual(self.surface.get_at((0, 10))[:3], (0, 0, 0))

    def test_textured_particles_tint_copies_without_mutating_source(self):
        texture = pygame.Surface((4, 2), pygame.SRCALPHA)
        texture.fill((255, 255, 255, 255))
        original_pixels = tuple(
            texture.get_at((x, y))
            for y in range(texture.get_height())
            for x in range(texture.get_width())
        )
        self.renderer.draw_particles(
            [((50, 40), 12, (0, 255, 0, 255), 30, texture, 1)]
        )
        pixel = self.surface.get_at((50, 40))
        self.assertGreater(pixel.g, 0)
        actual_pixels = tuple(
            texture.get_at((x, y))
            for y in range(texture.get_height())
            for x in range(texture.get_width())
        )
        self.assertEqual(actual_pixels, original_pixels)

    def test_particle_component_renders_through_scene_with_host_world_position(self):
        manager = SceneManager()
        scene = manager.create_scene("rendered-particles")
        manager.load_scene(scene)
        host = scene.create_object("host")
        host.transform.position = (50, 40)
        system = host.add_component(ParticleSystem())
        system.burst(
            ParticleConfig(
                emission_rate=0,
                speed=0,
                lifetime=2,
                initial_size=8,
                final_size=8,
                initial_color=(255, 0, 0, 255),
                final_color=(255, 0, 0, 255),
                initial_alpha=255,
                final_alpha=255,
            ),
            1,
        )
        self.surface.fill((0, 0, 0, 255))
        manager.render(self.renderer)
        self.assertEqual(self.surface.get_at((50, 40))[:3], (255, 0, 0))

    def test_invalid_particle_records_raise_clear_errors(self):
        with self.assertRaises(ValueError):
            self.renderer.draw_particles([((0, 0), 1, (255, 255, 255), 0, None, 2)])
        with self.assertRaises(TypeError):
            self.renderer.draw_particles([((0, 0), 1, (255, 255, 255), 0, object(), 1)])


if __name__ == "__main__":
    unittest.main()
