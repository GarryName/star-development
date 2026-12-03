"""Run with `star-engine demo` or `python examples/engine/moving_shape.py`."""

from star_engine import Engine, EngineSettings


def main() -> None:
    size = 48
    x, y = 100.0, 100.0
    velocity_x, velocity_y = 220.0, 180.0

    def update(delta_time: float) -> None:
        nonlocal x, y, velocity_x, velocity_y
        x += velocity_x * delta_time
        y += velocity_y * delta_time
        if x < 0 or x + size > 800:
            velocity_x = -velocity_x
            x = max(0, min(x, 800 - size))
        if y < 0 or y + size > 600:
            velocity_y = -velocity_y
            y = max(0, min(y, 600 - size))

    def draw(renderer) -> None:
        renderer.draw_rect(x, y, size, size, (255, 190, 70))
        renderer.draw_circle(400, 300, 64, (50, 100, 150), width=3)
        renderer.draw_line((20, 20), (780, 580), (100, 110, 130), width=2)

    with Engine(EngineSettings(title="STAR Engine - Moving Shape")) as engine:
        engine.run(update=update, draw=draw)


if __name__ == "__main__":
    main()
