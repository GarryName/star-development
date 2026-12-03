"""Physics-only and scene-render timing benchmark for STAR Engine."""

from __future__ import annotations

from pathlib import Path
import platform
import statistics
import sys
import time

import pygame
import pymunk

from star_engine import BodyType, BoxCollider, CircleCollider, EngineSettings, RigidBody2D, SceneManager
from star_engine.graphics.renderer import Renderer


def _measure(body_count: int, *, crowded: bool, frames: int = 180) -> dict[str, tuple[float, float, float]]:
    manager = SceneManager()
    scene = manager.create_scene(f"benchmark-{body_count}-{crowded}")
    world = scene.physics_world
    world.frequency = 60
    world.max_substeps = 8
    world.max_frame_time = 0.25

    floor = scene.create_object("floor")
    floor.transform.position = (480, 620)
    floor.add_component(RigidBody2D(BodyType.STATIC))
    floor.add_component(BoxCollider((920, 30), friction=0.75, restitution=0.1))

    for index in range(body_count):
        obj = scene.create_object(f"body-{index}")
        if crowded:
            x = 380 + (index % 10) * 18
            y = 100 + (index // 10) * 18
        else:
            x = 35 + (index % 30) * 29
            y = 20 + (index // 30) * 30
        obj.transform.position = (x, y)
        obj.add_component(RigidBody2D(mass=1 + (index % 4) * 0.2))
        if index % 2:
            obj.add_component(CircleCollider(8, friction=0.6, restitution=0.15))
        else:
            obj.add_component(BoxCollider((16, 16), friction=0.6, restitution=0.15))
    manager.load_scene(scene)

    surface = pygame.Surface((960, 640), pygame.SRCALPHA)
    renderer = Renderer(surface)
    physics_ms: list[float] = []
    render_ms: list[float] = []
    total_ms: list[float] = []
    for frame in range(frames):
        started = time.perf_counter()
        manager.update(1 / 60)
        after_update = time.perf_counter()
        scene.render(renderer)
        ended = time.perf_counter()
        if frame >= 15:
            physics_ms.append(world.diagnostics.update_seconds * 1000)
            render_ms.append((ended - after_update) * 1000)
            total_ms.append((ended - started) * 1000)
    world.cleanup()

    def summary(values: list[float]) -> tuple[float, float, float]:
        return statistics.fmean(values), statistics.median(values), max(values)

    return {
        "physics": summary(physics_ms),
        "render": summary(render_ms),
        "total": summary(total_ms),
    }


def main() -> None:
    print(
        f"CPU: {platform.processor() or platform.machine()} ({platform.machine()}, "
        f"{platform.node()}, {__import__('os').cpu_count()} logical processors)"
    )
    print(f"Python: {sys.version.split()[0]} | Pygame CE: {pygame.version.ver} | Pymunk: {pymunk.version}")
    print("Timings in ms/frame; average / median / worst. 15 warmup frames excluded; 165 measured.")
    print("Physics time is PhysicsWorld.update only; render time is Scene.render on a headless Surface.")
    print("Scenario          Bodies   Physics avg/med/max    Render avg/med/max      Total avg/med/max")
    for crowded in (False, True):
        label = "crowded" if crowded else "spaced"
        for count in (100, 500, 1000):
            result = _measure(count, crowded=crowded)
            fmt = lambda values: "/".join(f"{value:.3f}" for value in values)
            print(
                f"{label:16} {count:5}   {fmt(result['physics']):21} "
                f"{fmt(result['render']):21} {fmt(result['total'])}"
            )


if __name__ == "__main__":
    main()
