"""Deterministic headless benchmark for STAR script parse/load/callback overhead."""

from pathlib import Path
import os
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from star_engine import Engine
from star_engine.scripting.script_component import ScriptComponent


def main(*, script_count: int = 100, frames: int = 120) -> dict[str, float]:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "scripts").mkdir()
        (root / "assets").mkdir()
        script = root / "scripts" / "benchmark.st"
        script.write_text(
            "remember counter as 0\n"
            "create action on_update(delta_time)\n"
            "change counter by 1\n"
            "end\n",
            encoding="utf-8",
        )
        engine = Engine(project_root=root)
        try:
            scene = engine.scene_manager.create_scene("benchmark")
            for index in range(script_count):
                obj = scene.create_object(f"script-{index}")
                obj.add_component(ScriptComponent(engine.scripting, "scripts/benchmark.st"))
            engine.scene_manager.load_scene(scene)

            started = time.perf_counter()
            for _ in range(frames):
                scene.update(1 / 60)
            elapsed = time.perf_counter() - started
            metrics = tuple(
                runtime.metrics for runtime in tuple(engine.scripting._runtimes)
            )
            return {
                "script_count": float(script_count),
                "frames": float(frames),
                "callback_count": float(sum(metric.callback_count for metric in metrics)),
                "elapsed_seconds": elapsed,
                "average_frame_ms": elapsed * 1000 / frames,
                "parse_seconds": sum(metric.parse_seconds for metric in metrics),
                "load_seconds": sum(metric.load_seconds for metric in metrics),
                "callback_seconds": sum(metric.callback_seconds for metric in metrics),
            }
        finally:
            engine.close()


if __name__ == "__main__":
    measurements = main()
    print(
        "STAR scripting benchmark:",
        f"{measurements['script_count']:.0f} scripts,"
        f" {measurements['callback_count']:.0f} callbacks,"
        f" {measurements['average_frame_ms']:.3f} ms/frame,"
        f" {measurements['elapsed_seconds']:.3f} s total",
    )
