"""Interactive keyboard-controlled showcase of STAR Engine particle effects."""

from pathlib import Path

import pygame

from particle_presets import PRESETS
from star_engine import Component, Engine, EngineSettings, ParticleSystem, TextRenderer
from star_engine.graphics.renderer import Renderer

CONTINUOUS = ("dust", "rain", "snow", "sparks", "smoke", "magic")
BURSTS = ("collectible", "explosion")


class ParticleControls(Component):
    def __init__(self, engine: Engine, system: ParticleSystem, emitters) -> None:
        super().__init__()
        self.engine = engine
        self.system = system
        self.emitters = emitters

    def on_update(self, delta_time: float) -> None:
        for index, name in enumerate(CONTINUOUS, start=1):
            if self.engine.input.was_action_pressed(f"effect_{index}"):
                emitter = self.emitters[name]
                if emitter.emitting:
                    emitter.stop()
                    print(f"{name}: stopped")
                else:
                    emitter.start()
                    print(f"{name}: emitting")
        for index, name in enumerate(BURSTS, start=7):
            if self.engine.input.was_action_pressed(f"effect_{index}"):
                config = PRESETS[name]
                self.system.burst(config, min(config.max_particles, 90), seed=index)
                print(f"{name}: burst")


def main(*, max_frames: int | None = None) -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(title="STAR Engine - Particle Showcase", width=960, height=640),
        project_root=project_root,
    ) as engine:
        for index in range(1, 9):
            engine.input.bind_action(f"effect_{index}", str(index))

        scene = engine.scene_manager.create_scene("particles")
        host = scene.create_object("Particle Effects")
        host.transform.position = (480, 320)
        system = host.add_component(ParticleSystem(max_particles=3000))
        emitters = {
            "dust": system.add_emitter(PRESETS["dust"], position=(-260, 100)),
            "rain": system.add_emitter(PRESETS["rain"], position=(0, -300)),
            "snow": system.add_emitter(PRESETS["snow"], position=(0, -300)),
            "sparks": system.add_emitter(PRESETS["sparks"], position=(-100, 70)),
            "smoke": system.add_emitter(PRESETS["smoke"], position=(100, 100)),
            "magic": system.add_emitter(PRESETS["magic"], position=(260, 80)),
        }
        host.add_component(ParticleControls(engine, system, emitters))
        engine.scene_manager.load_scene(scene)
        text = TextRenderer(engine.renderer)

        def draw_overlay(renderer: Renderer) -> None:
            renderer.draw_rect(8, 8, 520, 108, (10, 18, 30, 210))
            text.draw_text("STAR Engine particle showcase", 20, 16, size=22)
            text.draw_text(
                "1 Dust  2 Rain  3 Snow  4 Sparks  5 Smoke  6 Magic",
                20,
                48,
                size=16,
            )
            text.draw_text("7 Collectible burst  8 Explosion burst", 20, 76, size=16)

        print("Toggle continuous particle effects with 1-6; trigger bursts with 7-8.")
        engine.run(draw=draw_overlay, max_frames=max_frames)


if __name__ == "__main__":
    main()
