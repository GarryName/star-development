"""Sprite-sheet idle, walking, and running animations driven by keyboard input."""

from pathlib import Path

from star_engine import (
    AnimationClip,
    AnimationComponent,
    AnimationPlayer,
    Component,
    Engine,
    EngineSettings,
    SpriteComponent,
    SpriteSheet,
    Vector2,
)


class CharacterController(Component):
    def __init__(self, engine: Engine, player: AnimationPlayer) -> None:
        super().__init__()
        self.engine = engine
        self.animation = player
        self.walk_speed = 170.0
        self.run_speed = 300.0

    def on_update(self, delta_time: float) -> None:
        controls = self.engine.input
        horizontal = float(controls.is_action_down("right")) - float(
            controls.is_action_down("left")
        )
        vertical = float(controls.is_action_down("down")) - float(
            controls.is_action_down("up")
        )
        running = controls.is_action_down("run")
        moving = bool(horizontal or vertical)
        if moving:
            if horizontal and vertical:
                horizontal *= 2**-0.5
                vertical *= 2**-0.5
            speed = self.run_speed if running else self.walk_speed
            self.game_object.transform.translate(
                Vector2(horizontal, vertical) * speed * delta_time
            )
            self.animation.play("run" if running else "walk")
        else:
            self.animation.play("idle")


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    with Engine(
        EngineSettings(title="STAR Engine - Sprite Animation"),
        project_root=project_root,
        asset_directory=Path("examples") / "engine" / "assets",
    ) as engine:
        engine.input.bind_action("up", "w")
        engine.input.bind_action("down", "s")
        engine.input.bind_action("left", "a")
        engine.input.bind_action("right", "d")
        engine.input.bind_action("run", ("left shift", "right shift"))

        sheet = SpriteSheet(
            engine.assets,
            "character_sheet.png",
            32,
            40,
            columns=4,
            rows=3,
        )
        player = AnimationPlayer(
            sheet,
            [
                AnimationClip("idle", [0, 1, 2, 3], frame_duration=0.28),
                AnimationClip("walk", [4, 5, 6, 7], frame_duration=0.12),
                AnimationClip("run", [8, 9, 10, 11], frame_duration=0.075),
            ],
            max_delta_time=0.1,
        )
        player.play("idle")

        scene = engine.scene_manager.create_scene("animation-demo")
        character = scene.create_object("Character")
        character.transform.position = (384, 280)
        character.add_component(SpriteComponent(engine.assets, "character_sheet.png"))
        character.add_component(CharacterController(engine, player))
        character.add_component(AnimationComponent(player))
        engine.scene_manager.load_scene(scene)
        print("Move with WASD; hold Shift to run.")
        engine.run()


if __name__ == "__main__":
    main()
