"""Move a player sprite through a scrolling world using WASD and camera zoom."""

from pathlib import Path

from star_engine import Camera2D, Component, Engine, EngineSettings, SpriteComponent, Vector2
from star_engine.graphics.renderer import Renderer
from star_engine.scene.scene import Scene


class DemoScene(Scene):
    def on_render(self, renderer: Renderer) -> None:
        renderer.draw_rect(-1200, -900, 2400, 1800, (37, 57, 48))
        for x in range(-1200, 1201, 100):
            renderer.draw_line((x, -900), (x, 900), (45, 68, 57))
        for y in range(-900, 901, 100):
            renderer.draw_line((-1200, y), (1200, y), (45, 68, 57))


class PlayerController(Component):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.speed = 280.0

    def on_update(self, delta_time: float) -> None:
        controls = self.engine.input
        x = float(controls.is_action_down("right")) - float(controls.is_action_down("left"))
        y = float(controls.is_action_down("down")) - float(controls.is_action_down("up"))
        if x and y:
            x *= 2**-0.5
            y *= 2**-0.5
        self.game_object.transform.translate(Vector2(x, y) * self.speed * delta_time)
        wheel_y = controls.mouse_wheel[1]
        if wheel_y:
            camera = self.game_object.scene.camera
            camera.zoom = min(4.0, max(0.35, camera.zoom * 1.12**wheel_y))


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(title="STAR Engine - Sprite and Camera"),
        project_root=project_root,
        asset_directory=Path("examples") / "engine" / "assets",
    ) as engine:
        for action, key in (
            ("up", "w"),
            ("down", "s"),
            ("left", "a"),
            ("right", "d"),
        ):
            engine.input.bind_action(action, key)

        scene = DemoScene("sprite-camera")
        camera = Camera2D(
            position=(0, 0),
            boundaries=(-1200, -900, 2400, 1800),
            follow_smoothing=0.18,
        )
        scene.camera = camera
        player = scene.create_object("Player")
        camera.follow(player)
        player.add_component(PlayerController(engine))
        player.add_component(SpriteComponent(engine.assets, "player.png"))
        engine.scene_manager.add_scene(scene)
        engine.scene_manager.load_scene(scene)
        print("Move with WASD; use the mouse wheel to zoom the camera.")
        engine.run()


if __name__ == "__main__":
    main()
