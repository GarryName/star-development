from __future__ import annotations

from dataclasses import asdict, dataclass
import platform
import statistics
import sys
import time
from typing import Callable

import pygame


@dataclass(frozen=True, slots=True)
class BenchmarkEnvironment:
    operating_system: str
    machine: str
    processor: str
    python_version: str
    pygame_ce_version: str
    pymunk_version: str
    engine_version: str
    resolution: tuple[int, int]
    target_fps: int


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    name: str
    repetitions: int
    warmup_seconds: float
    duration_seconds: float
    average_seconds: float
    median_seconds: float
    worst_seconds: float
    p95_seconds: float
    p99_seconds: float
    environment: BenchmarkEnvironment


class BenchmarkRunner:
    """Runs deterministic callable benchmarks and produces repeatable results."""

    def __init__(self, environment: BenchmarkEnvironment) -> None:
        if not isinstance(environment, BenchmarkEnvironment):
            raise TypeError("environment must be a BenchmarkEnvironment")
        self.environment = environment

    def run(
        self,
        name: str,
        operation: Callable[[], None],
        *,
        repetitions: int = 5,
        warmup_seconds: float = 1.0,
    ) -> BenchmarkResult:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("benchmark name must be non-empty")
        if type(repetitions) is not int or repetitions < 1:
            raise ValueError("repetitions must be positive")
        if type(warmup_seconds) not in (int, float) or warmup_seconds < 0:
            raise ValueError("warmup_seconds must be non-negative")
        warmup_end = time.perf_counter() + float(warmup_seconds)
        while time.perf_counter() < warmup_end:
            operation()

        timings: list[float] = []
        for _ in range(repetitions):
            started = time.perf_counter()
            operation()
            timings.append(time.perf_counter() - started)
        ordered = sorted(timings)
        count = len(ordered)
        p95 = ordered[min(count - 1, int(count * 0.95))]
        p99 = ordered[min(count - 1, int(count * 0.99))]
        return BenchmarkResult(
            name=name,
            repetitions=repetitions,
            warmup_seconds=float(warmup_seconds),
            duration_seconds=sum(timings),
            average_seconds=statistics.fmean(timings),
            median_seconds=statistics.median(timings),
            worst_seconds=max(timings),
            p95_seconds=p95,
            p99_seconds=p99,
            environment=self.environment,
        )


def current_benchmark_environment(
    *,
    resolution: tuple[int, int],
    target_fps: int,
) -> BenchmarkEnvironment:
    try:
        import pymunk
        pymunk_version = getattr(pymunk, "version", "unknown")
    except Exception:
        pymunk_version = "not-installed"
    from star_engine import __version__
    return BenchmarkEnvironment(
        operating_system=f"{platform.system()} {platform.release()}",
        machine=platform.machine(),
        processor=platform.processor() or "unknown",
        python_version=sys.version.replace("\n", " "),
        pygame_ce_version=pygame.version.ver,
        pymunk_version=str(pymunk_version),
        engine_version=__version__,
        resolution=resolution,
        target_fps=target_fps,
    )
