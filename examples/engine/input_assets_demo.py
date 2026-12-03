"""Move the loaded player image with WASD; click to move it to the mouse."""

from pathlib import Path

import pygame

from star_engine import Component, Engine, EngineSettings, InputManager, Vector2
from star_engine.graphics.renderer import Renderer


class PlayerController(Component):
    def __init__(
        self,
        input_manager: InputManager,
        image: pygame.Surface,
        window_size: tuple[int, int],
    ) -> None:
        super().__init__()
        self.input = input_manager
        self.image = image
        self.window_width, self.window_height = window_size
        self.speed = 260.0

    def on_update(self, delta_time: float) -> None:
        transform = self.game_object.transform
        position = transform.position
        if self.input.was_mouse_button_pressed(1):
            mouse_x, mouse_y = self.input.mouse_position
            position = Vector2(mouse_x, mouse_y) - Vector2(
                self.image.get_width() / 2,
                self.image.get_height() / 2,
            )

        direction_x = float(self.input.is_action_down("move_right")) - float(
            self.input.is_action_down("move_left")
        )
        direction_y = float(self.input.is_action_down("move_down")) - float(
            self.input.is_action_down("move_up")
        )
        if direction_x and direction_y:
            direction_x *= 2**-0.5
            direction_y *= 2**-0.5
        position += Vector2(direction_x, direction_y) * (self.speed * delta_time)
        transform.position = Vector2(
            min(max(position.x, 0), self.window_width - self.image.get_width()),
            min(max(position.y, 0), self.window_height - self.image.get_height()),
        )

    def on_render(self, renderer: Renderer) -> None:
        position = self.game_object.transform.world_position
        renderer.draw_image(self.image, position.x, position.y)


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(title="STAR Engine - Input and Assets"),
        project_root=project_root,
        asset_directory=Path("examples") / "engine" / "assets",
    ) as engine:
        engine.input.bind_action("move_up", "w")
        engine.input.bind_action("move_down", "s")
        engine.input.bind_action("move_left", "a")
        engine.input.bind_action("move_right", "d")

        player_image = engine.assets.load_image("player.png")
        cached_image = engine.assets.load_image("player.png")
        print(f"Asset cache reused: {player_image is cached_image}")

        scene = engine.scene_manager.create_scene("input-demo")
        player = scene.create_object("Player")
        player.transform.position = (382, 282)
        player.add_component(
            PlayerController(engine.input, player_image, (800, 600))
        )
        engine.scene_manager.load_scene(scene)
        engine.run()


if __name__ == "__main__":
    main()
