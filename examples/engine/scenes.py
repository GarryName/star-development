"""Run with `python examples/engine/scenes.py`."""

from star_engine import Component, Engine, EngineSettings


class PlayerMarker(Component):
    def on_render(self, renderer) -> None:
        position = self.game_object.transform.world_position
        renderer.draw_rect(position.x, position.y, 36, 36, (75, 190, 255))


def main() -> None:
    with Engine(EngineSettings(title="STAR Engine - Scene Example")) as engine:
        menu = engine.scene_manager.create_scene("menu")
        level = engine.scene_manager.create_scene("level")
        player = level.create_object("Player")
        player.transform.position = (120, 100)
        player.add_component(PlayerMarker())
        engine.scene_manager.load_scene(level)
        engine.run()


if __name__ == "__main__":
    main()
