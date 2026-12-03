from collections.abc import Callable
import math
from pathlib import Path
from typing import TypeAlias

import pygame

from star_engine.core.events import EngineEvent
from star_engine.core.logging_config import get_logger
from star_engine.core.settings import EngineSettings
from star_engine.audio.audio_manager import AudioManager
from star_engine.errors import EngineError
from star_engine.graphics.renderer import Renderer
from star_engine.input.input_manager import InputManager
from star_engine.resources.asset_manager import AssetManager
from star_engine.scene.scene_manager import SceneManager
from star_engine.scripting.script_manager import ScriptManager
from star_engine.performance.profiler import EngineProfiler

UpdateCallback: TypeAlias = Callable[[float], None]
DrawCallback: TypeAlias = Callable[[Renderer], None]
EventCallback: TypeAlias = Callable[[EngineEvent], None]


class Engine:
    def __init__(
        self,
        settings: EngineSettings | None = None,
        *,
        project_root: str | Path | None = None,
        asset_directory: str | Path = "assets",
        script_max_steps: int = 10_000,
        profiling: bool = False,
    ):
        self.settings = settings or EngineSettings()
        if type(script_max_steps) is not int or script_max_steps < 1:
            raise ValueError("script_max_steps must be a positive integer")
        self._logger = get_logger()
        self._running = False
        self._closed = False
        assets = AssetManager(
            project_root if project_root is not None else Path.cwd(),
            asset_directory=asset_directory,
        )
        try:
            pygame.display.init()
            surface = pygame.display.set_mode((self.settings.width, self.settings.height))
            pygame.display.set_caption(self.settings.title)
        except pygame.error as exc:
            pygame.display.quit()
            raise EngineError(f"Could not create the game window: {exc}") from exc
        self.renderer = Renderer(surface)
        self._clock = pygame.time.Clock()
        self.scene_manager = SceneManager()
        self.input = InputManager()
        self.input_manager = self.input
        self.assets = assets
        self.audio = AudioManager(self.assets, self.settings.audio)
        self.audio_manager = self.audio
        self.scripting = ScriptManager(self, max_steps=script_max_steps)
        self.script_manager = self.scripting
        self.profiler = EngineProfiler(enabled=profiling)
        self.profiler.attach(self)
        if self.settings.audio.auto_initialize:
            try:
                self.audio.initialize()
            except Exception as exc:
                try:
                    self.audio.close()
                except Exception as cleanup_error:
                    exc.add_note(f"Audio initialization cleanup also failed: {cleanup_error}")
                finally:
                    pygame.display.quit()
                raise
        self._logger.info(
            "Initialized %r at %dx%d (%d FPS target)",
            self.settings.title,
            self.settings.width,
            self.settings.height,
            self.settings.target_fps,
        )

    @property
    def running(self) -> bool:
        return self._running

    def run(
        self,
        update: UpdateCallback | None = None,
        draw: DrawCallback | None = None,
        on_event: EventCallback | None = None,
        *,
        max_frames: int | None = None,
    ) -> None:
        if self._closed:
            raise EngineError("A closed engine cannot be run")
        if self._running:
            raise EngineError("The engine loop is already running")
        if max_frames is not None and (type(max_frames) is not int or max_frames < 0):
            raise ValueError("max_frames must be a non-negative integer or None")

        self._running = True
        frame_count = 0
        self._logger.info("Starting the game loop")
        try:
            while self._running:
                self.profiler.begin_frame()
                self.input.begin_frame()
                self.scripting.begin_frame()
                for native_event in pygame.event.get():
                    self.input.process_event(native_event)
                    event = EngineEvent(
                        "quit" if native_event.type == pygame.QUIT else "other",
                        native_event,
                    )
                    if on_event is not None:
                        on_event(event)
                    if event.kind == "quit":
                        self._running = False
                if not self._running:
                    break

                delta_time = self._clock.tick(self.settings.target_fps) / 1000.0
                if not math.isfinite(delta_time) or delta_time < 0:
                    raise EngineError("The frame clock returned an invalid delta time")
                with self.profiler.measure("audio"):
                    self.audio.update()
                active_scene = self.scene_manager.active_scene
                if active_scene is not None and active_scene.camera is not None:
                    active_scene.camera.viewport_rect(self.renderer.size)
                with self.profiler.measure("update"):
                    self.scene_manager.update(delta_time)
                    if update is not None:
                        update(delta_time)
                self.scripting.flush_scene_transitions()
                with self.profiler.measure("render"):
                    self.renderer.clear(self.settings.background)
                    self.scene_manager.render(self.renderer)
                    self.scripting.render_overlay(self.renderer)
                    if draw is not None:
                        draw(self.renderer)
                pygame.display.flip()
                self.profiler.end_frame()

                frame_count += 1
                if max_frames is not None and frame_count >= max_frames:
                    self._running = False
        except pygame.error as exc:
            raise EngineError(f"Game loop failed: {exc}") from exc
        finally:
            self._running = False
            self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._running = False
        try:
            self.scripting.close()
        finally:
            try:
                self.scene_manager.unload_active_scene()
            finally:
                try:
                    self.audio.close()
                finally:
                    try:
                        self.assets.unload_all()
                    finally:
                        pygame.display.quit()
                        self._closed = True
                        self._logger.info("Game window closed")

    def __enter__(self) -> "Engine":
        if self._closed:
            raise EngineError("A closed engine cannot be entered")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
