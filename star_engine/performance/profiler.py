from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import math
import statistics
import time
import tracemalloc
from typing import Iterator


@dataclass(frozen=True, slots=True)
class FrameStatistics:
    frames: int
    current_fps: float
    average_fps: float
    minimum_fps: float
    maximum_fps: float
    average_frame_ms: float
    median_frame_ms: float
    p95_frame_ms: float
    p99_frame_ms: float
    maximum_frame_ms: float
    frame_time_spikes: int


@dataclass(frozen=True, slots=True)
class MemorySnapshot:
    python_current_bytes: int
    python_peak_bytes: int
    asset_cache_bytes: int
    loaded_textures: int
    active_game_objects: int
    active_components: int
    active_particles: int
    active_physics_bodies: int
    script_instances: int


class EngineProfiler:
    """Low-overhead opt-in frame and memory diagnostics."""

    def __init__(self, *, enabled: bool = False, spike_threshold_ms: float = 20.0) -> None:
        if type(enabled) is not bool:
            raise TypeError("enabled must be a boolean")
        if type(spike_threshold_ms) not in (int, float) or spike_threshold_ms <= 0:
            raise ValueError("spike_threshold_ms must be positive")
        self.enabled = enabled
        self.spike_threshold_ms = float(spike_threshold_ms)
        self._frame_times_ms: list[float] = []
        self._sections: dict[str, list[float]] = {}
        self._frame_started = 0.0
        self._engine = None
        self._tracemalloc_started = False

    def attach(self, engine) -> None:
        self._engine = engine

    def begin_frame(self) -> None:
        if not self.enabled:
            return
        self._frame_started = time.perf_counter()

    def end_frame(self) -> None:
        if not self.enabled:
            return
        elapsed = (time.perf_counter() - self._frame_started) * 1000.0
        if math.isfinite(elapsed) and elapsed >= 0:
            self._frame_times_ms.append(elapsed)

    @contextmanager
    def measure(self, name: str) -> Iterator[None]:
        if not self.enabled:
            yield
            return
        started = time.perf_counter()
        try:
            yield
        finally:
            elapsed = (time.perf_counter() - started) * 1000.0
            self._sections.setdefault(name, []).append(elapsed)

    def section_seconds(self, name: str) -> tuple[float, ...]:
        return tuple(self._sections.get(name, ()))

    def reset(self) -> None:
        self._frame_times_ms.clear()
        self._sections.clear()

    def statistics(self) -> FrameStatistics:
        frames = len(self._frame_times_ms)
        if frames == 0:
            return FrameStatistics(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0)
        ordered = sorted(self._frame_times_ms)
        average = statistics.fmean(ordered)
        fps = [1000.0 / value for value in ordered if value > 0]
        if not fps:
            fps = [0.0]
        percentile95 = ordered[min(frames - 1, math.ceil(frames * 0.95) - 1)]
        percentile99 = ordered[min(frames - 1, math.ceil(frames * 0.99) - 1)]
        return FrameStatistics(
            frames=frames,
            current_fps=(fps[0] if fps else 0.0),
            average_fps=statistics.fmean(fps),
            minimum_fps=min(fps),
            maximum_fps=max(fps),
            average_frame_ms=average,
            median_frame_ms=statistics.median(ordered),
            p95_frame_ms=percentile95,
            p99_frame_ms=percentile99,
            maximum_frame_ms=max(ordered),
            frame_time_spikes=sum(value >= self.spike_threshold_ms for value in ordered),
        )

    def start_tracing(self) -> None:
        if not self._tracemalloc_started:
            tracemalloc.start()
            self._tracemalloc_started = True

    def stop_tracing(self) -> None:
        if self._tracemalloc_started:
            tracemalloc.stop()
            self._tracemalloc_started = False

    def memory_snapshot(self) -> MemorySnapshot:
        if self._tracemalloc_started:
            current, peak = tracemalloc.get_traced_memory()
        else:
            current, peak = 0, 0

        asset_cache_bytes = 0
        loaded_textures = 0
        active_objects = 0
        active_components = 0
        active_particles = 0
        active_bodies = 0
        scripts = 0
        if self._engine is not None:
            assets = getattr(self._engine, "assets", None)
            if assets is not None:
                loaded_textures = assets.cached_image_count
                asset_cache_bytes = sum(
                    surface.get_width() * surface.get_height() * 4
                    for surface in getattr(assets, "_images", {}).values()
                )
            scene_manager = getattr(self._engine, "scene_manager", None)
            if scene_manager is not None:
                for scene in scene_manager.scenes:
                    active_objects += len(scene.objects)
                    for game_object in scene.objects:
                        active_components += len(game_object.components)
                        for component in game_object.components:
                            particle_count = getattr(component, "particle_count", None)
                            if isinstance(particle_count, int):
                                active_particles += particle_count
                    world = scene._physics_world
                    if world is not None:
                        active_bodies += len(world._bodies)
            scripting = getattr(self._engine, "scripting", None)
            if scripting is not None:
                scripts = scripting.active_runtime_count
        return MemorySnapshot(
            python_current_bytes=current,
            python_peak_bytes=peak,
            asset_cache_bytes=asset_cache_bytes,
            loaded_textures=loaded_textures,
            active_game_objects=active_objects,
            active_components=active_components,
            active_particles=active_particles,
            active_physics_bodies=active_bodies,
            script_instances=scripts,
        )
