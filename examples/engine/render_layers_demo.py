"""Layered scene with parallax backgrounds and transparent sprite effects."""

from pathlib import Path

import pygame

from star_engine import (
    Camera2D,
    Component,
    Engine,
    EngineSettings,
    ParallaxBackground,
    ParallaxLayer,
    SpriteComponent,
    TextRenderer,
    Vector2,
)
from star_engine.graphics.renderer import Renderer


class PlayerController(Component):
    def __init__(self, engine: Engine, sprite: SpriteComponent) -> None:
        super().__init__()
        self.engine = engine
        self.sprite = sprite

    def on_update(self, delta_time: float) -> None:
        input_manager = self.engine.input
        x = float(input_manager.is_action_down("right")) - float(
            input_manager.is_action_down("left")
        )
        y = float(input_manager.is_action_down("down")) - float(
            input_manager.is_action_down("up")
        )
        if x and y:
            x *= 2**-0.5
            y *= 2**-0.5
        self.game_object.transform.translate(Vector2(x, y) * 220 * delta_time)
        if input_manager.was_action_pressed("fade"):
            self.sprite.fade_to(0.25 if self.sprite.opacity > 0.5 else 1.0, 0.5)


class TransparentEffect(Component):
    def on_render(self, renderer: Renderer) -> None:
        position = self.game_object.transform.world_position
        renderer.draw_circle(
            position.x,
            position.y,
            38,
            (80, 190, 255, 75),
        )
        renderer.draw_ellipse(
            position.x - 26,
            position.y - 26,
            52,
            52,
            (150, 225, 255, 55),
            outline_width=2,
        )


class ForegroundObject(Component):
    def on_render(self, renderer: Renderer) -> None:
        position = self.game_object.transform.world_position
        renderer.draw_rect(
            position.x - 10,
            position.y - 55,
            20,
            55,
            (83, 52, 38),
        )
        renderer.draw_polygon(
            [
                (position.x - 42, position.y - 35),
                (position.x, position.y - 105),
                (position.x + 42, position.y - 35),
            ],
            (36, 112, 69, 220),
        )


def _parallax_surface(size: tuple[int, int], color: tuple[int, int, int, int], peaks: int):
    surface = pygame.Surface(size, pygame.SRCALPHA)
    points = [(0, size[1])]
    for index in range(peaks * 2 + 1):
        x = round(index * size[0] / (peaks * 2))
        y = round(size[1] * (0.32 if index % 2 else 0.78))
        points.append((x, y))
    points.append((size[0], size[1]))
    pygame.draw.polygon(surface, color, points)
    return surface


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(title="STAR Engine - Rendering Layers"),
        project_root=project_root,
        asset_directory=Path("examples") / "engine" / "assets",
    ) as engine:
        for action, key in (
            ("up", "w"),
            ("down", "s"),
            ("left", "a"),
            ("right", "d"),
            ("fade", "f"),
        ):
            engine.input.bind_action(action, key)

        scene = engine.scene_manager.create_scene("render-layers")
        scene.create_layer("scenery", -10, opacity=0.95)
        scene.create_layer("actors", 0)
        scene.create_layer("foreground", 10)
        scene.create_layer("effects", 20, opacity=0.85)

        camera = Camera2D(
            position=(400, 300),
            viewport=(0, 0, 800, 600),
            boundaries=(0, 0, 1600, 900),
            follow_smoothing=0.2,
        )
        scene.camera = camera
        parallax = ParallaxBackground(camera)
        parallax.add_layer(
            ParallaxLayer(
                _parallax_surface((400, 300), (62, 92, 130, 255), 3),
                speed=(0.2, 0.15),
                repeat=True,
                scale=2,
                opacity=0.8,
            )
        )
        parallax.add_layer(
            ParallaxLayer(
                _parallax_surface((300, 240), (61, 110, 82, 230), 5),
                speed=(0.55, 0.3),
                repeat=True,
                scale=2,
            )
        )
        scene.parallax_background = parallax

        for index, position in enumerate(((180, 520), (640, 500), (1100, 550))):
            foreground = scene.create_object(
                f"foreground-{index}",
                layer="foreground",
                draw_priority=index,
            )
            foreground.transform.position = position
            foreground.add_component(ForegroundObject())

        player = scene.create_object("Player", layer="actors")
        player.transform.position = (400, 300)
        sprite = player.add_component(
            SpriteComponent(
                engine.assets,
                "player.png",
                opacity=0.9,
                anchor=(0.5, 0.5),
            )
        )
        player.add_component(PlayerController(engine, sprite))
        effect = scene.create_object("Player Glow", layer="effects")
        effect.set_parent(player, keep_world=False)
        effect.transform.position = (0, 0)
        effect.add_component(TransparentEffect())

        engine.scene_manager.load_scene(scene)
        text = TextRenderer(engine.renderer)

        def draw_overlay(renderer: Renderer) -> None:
            text.draw_text(
                "WASD: move | F: fade player | layered parallax scene",
                14,
                14,
                size=18,
                color=(255, 255, 255),
            )

        print("Move with WASD. Press F to fade the player sprite.")
        engine.run(draw=draw_overlay)


if __name__ == "__main__":
    main()
