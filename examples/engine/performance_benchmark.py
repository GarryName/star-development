from __future__ import annotations

import os
import tempfile
from pathlib import Path
import json
import time
from dataclasses import asdict

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from star_engine import Engine, EngineSettings
from star_engine.performance.benchmark import (
    BenchmarkRunner,
    current_benchmark_environment,
)


def benchmark_object_counts(counts=(100, 500, 1000), repetitions=5) -> list[dict]:
    results = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "assets").mkdir()
        for count in counts:
            engine = Engine(
                EngineSettings(width=800, height=600, target_fps=60),
                project_root=root,
                profiling=True,
            )
            scene = engine.scene_manager.create_scene(f"objects-{count}")
            for index in range(count):
                scene.create_object(f"object-{index}")
            engine.scene_manager.load_scene(scene)
            runner = BenchmarkRunner(
                current_benchmark_environment(
                    resolution=(800, 600),
                    target_fps=60,
                )
            )

            def operation() -> None:
                scene.update(1 / 60)
                engine.renderer.clear((24, 28, 38))

            result = runner.run(
                f"{count}-game-objects",
                operation,
                repetitions=repetitions,
                warmup_seconds=0.25,
            )
            results.append({
                "name": result.name,
                "repetitions": result.repetitions,
                "warmup_seconds": result.warmup_seconds,
                "duration_seconds": result.duration_seconds,
                "average_seconds": result.average_seconds,
                "median_seconds": result.median_seconds,
                "worst_seconds": result.worst_seconds,
                "p95_seconds": result.p95_seconds,
                "p99_seconds": result.p99_seconds,
                "environment": asdict(result.environment),
            })
            engine.close()
    return results


if __name__ == "__main__":
    data = benchmark_object_counts()
    print(json.dumps(data, indent=2))
    output = Path(__file__).resolve().parents[2] / "docs" / "performance" / "BASELINE.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
