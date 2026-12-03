from __future__ import annotations

from pathlib import Path
import time
from typing import TYPE_CHECKING, Callable
from uuid import uuid4

from star_language.errors import StarError
from star_language.parser import parse

from star_engine.errors import EngineError
from star_engine.graphics.sprite_sheet import SpriteSheet
from star_engine.scene.game_object import GameObject
from star_engine.scripting.errors import ScriptError
from star_engine.scripting.script_runtime import CompiledScript, ScriptRuntime
from star_engine.scripting.backend import ScriptContext, ScriptBackendRegistry
from star_engine.scripting.backend import StarScriptBackend
from star_engine.scripting.python_backend import PythonScriptBackend

if TYPE_CHECKING:
    from star_engine.core.engine import Engine


class ScriptManager:
    """Loads STAR source, caches parsed programs, and issues validated handles."""

    def __init__(
        self,
        engine: Engine,
        *,
        max_steps: int = 10_000,
        output: Callable[[object], None] = print,
        max_source_bytes: int = 2_000_000,
    ) -> None:
        if type(max_steps) is not int or max_steps < 1:
            raise ValueError("max_steps must be a positive integer")
        if type(max_source_bytes) is not int or max_source_bytes < 1:
            raise ValueError("max_source_bytes must be a positive integer")
        if not callable(output):
            raise TypeError("output must be callable")
        self.engine = engine
        self.project_root = engine.assets.project_root
        self._max_steps = max_steps
        self.output = output
        self.max_source_bytes = max_source_bytes
        self._compiled: dict[Path, CompiledScript] = {}
        self._handles: dict[str, GameObject] = {}
        self._handles_by_object: dict[int, str] = {}
        self._resource_handles: dict[str, object] = {}
        self._resource_owners: dict[str, int] = {}
        self._sprite_sheets: dict[tuple[Path, int, int], SpriteSheet] = {}
        self._runtimes: set[ScriptRuntime] = set()
        self._pending_scene_requests: list[str] = []
        self._draw_commands: list[tuple[str, tuple[object, ...]]] = []
        self._text_renderer = None
        self._closed = False
        self._closing = False
        self.backends = ScriptBackendRegistry()
        from star_engine.scripting.script_runtime import ScriptRuntime
        self.backends.register(PythonScriptBackend())
        self.backends.register(StarScriptBackend())
        self._closing = False

    @property
    def cached_script_count(self) -> int:
        return len(self._compiled)

    @property
    def max_steps(self) -> int:
        return self._max_steps

    @max_steps.setter
    def max_steps(self, value: int) -> None:
        if type(value) is not int or value < 1:
            raise ValueError("max_steps must be a positive integer")
        self._max_steps = value
        for runtime in self._runtimes:
            runtime.interpreter.runtime.max_steps = value

    @property
    def active_runtime_count(self) -> int:
        return len(self._runtimes)

    @property
    def object_count(self) -> int:
        return sum(len(scene.objects) for scene in self.engine.scene_manager.scenes)

    @property
    def closed(self) -> bool:
        return self._closed

    def compile(self, path: str | Path, *, reload: bool = False) -> CompiledScript:
        self._ensure_open()
        self._ensure_not_closing()
        resolved = self.resolve_script_path(path)
        if not reload:
            cached = self._compiled.get(resolved)
            if cached is not None:
                return cached
        try:
            raw = resolved.read_bytes()
        except OSError as exc:
            raise ScriptError(f"Could not read STAR script {resolved}: {exc}") from exc
        if len(raw) > self.max_source_bytes:
            raise ScriptError(
                f"STAR script exceeds the {self.max_source_bytes}-byte source limit: {resolved}"
            )
        try:
            source = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ScriptError(f"STAR script is not valid UTF-8: {resolved}") from exc
        started = time.perf_counter()
        try:
            statements = parse(source)
        except StarError as exc:
            raise ScriptError(
                f"{resolved}:{exc.line}:{exc.column}: {exc.message}"
            ) from exc
        compiled = CompiledScript(
            resolved,
            statements,
            source,
            time.perf_counter() - started,
        )
        self._compiled[resolved] = compiled
        return compiled

    def load(
        self,
        path: str | Path,
        *,
        owner: GameObject | None = None,
        reload: bool = False,
    ) -> ScriptRuntime:
        self._ensure_open()
        self._ensure_not_closing()
        if owner is not None:
            self._validate_object(owner)
        started = time.perf_counter()
        compiled = self.compile(path, reload=reload)
        try:
            runtime = ScriptRuntime(self, compiled, owner, self.output)
            runtime.load_seconds = time.perf_counter() - started
            return runtime
        except ScriptError:
            raise
        except Exception as exc:
            raise ScriptError(
                f"{compiled.path}: script initialization failed: {type(exc).__name__}: {exc}"
            ) from exc

    def resolve_script_path(self, path: str | Path) -> Path:
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise ScriptError("Script path must be a non-empty relative .st path")
        candidate = Path(path)
        if candidate.is_absolute():
            raise ScriptError("Absolute STAR script paths are not permitted")
        if candidate.suffix.lower() != ".st":
            raise ScriptError("STAR script files must use the .st extension")
        resolved = (self.project_root / candidate).resolve()
        try:
            resolved.relative_to(self.project_root)
        except ValueError as exc:
            raise ScriptError("STAR script path escapes the configured project directory") from exc
        if not resolved.is_file():
            raise ScriptError(f"STAR script does not exist or is not a file: {resolved}")
        return resolved

    def handle_for(self, game_object: GameObject) -> str:
        self._ensure_open()
        self._validate_object(game_object)
        identity = id(game_object)
        token = self._handles_by_object.get(identity)
        if token is not None and self._handles.get(token) is game_object:
            return token
        token = uuid4().hex
        self._handles[token] = game_object
        self._handles_by_object[identity] = token
        return token

    def resolve_handle(self, handle: object) -> GameObject:
        self._ensure_open()
        if type(handle) is not str:
            raise EngineError("Game object handle must be a string")
        game_object = self._handles.get(handle)
        if game_object is None:
            raise EngineError("Unknown or expired game object handle")
        self._validate_object(game_object)
        return game_object

    def resource_handle(self, resource: object, *, owner: GameObject | None = None) -> str:
        self._ensure_open()
        token = uuid4().hex
        self._resource_handles[token] = resource
        if owner is not None:
            self._validate_object(owner)
            self._resource_owners[token] = id(owner)
        return token

    def resolve_resource(self, handle: object, resource_type: type):
        self._ensure_open()
        if type(handle) is not str:
            raise EngineError("Resource handle must be a string")
        resource = self._resource_handles.get(handle)
        if not isinstance(resource, resource_type):
            raise EngineError("Unknown, expired, or incompatible resource handle")
        return resource

    def release_resource(self, handle: object, resource: object) -> None:
        if type(handle) is not str or self._resource_handles.get(handle) is not resource:
            raise EngineError("Unknown or expired resource handle")
        del self._resource_handles[handle]
        self._resource_owners.pop(handle, None)

    def release_owner_resources(self, owner: GameObject) -> None:
        identity = id(owner)
        for token, owner_identity in tuple(self._resource_owners.items()):
            if owner_identity == identity:
                self._resource_owners.pop(token, None)
                self._resource_handles.pop(token, None)
    def sprite_sheet(self, path: str | Path, frame_width: int, frame_height: int) -> SpriteSheet:
        resolved = self.engine.assets.resolve_asset_path(path)
        key = (resolved, frame_width, frame_height)
        sheet = self._sprite_sheets.get(key)
        if sheet is None:
            sheet = SpriteSheet(self.engine.assets, path, frame_width, frame_height)
            self._sprite_sheets[key] = sheet
        return sheet

    def request_scene(self, name: str) -> None:
        self._ensure_open()
        if not isinstance(name, str):
            raise TypeError("Scene name must be a string")
        scene = self.engine.scene_manager.get_scene(name)
        if scene is None:
            raise EngineError(f"Unknown scene {name!r}")
        self._pending_scene_requests.append(scene.name)

    def begin_frame(self) -> None:
        self._draw_commands.clear()

    def queue_draw(self, kind: str, values: tuple[object, ...]) -> None:
        self._ensure_open()
        self._draw_commands.append((kind, values))

    def render_overlay(self, renderer) -> None:
        if not self._draw_commands:
            return
        from star_engine.graphics.text import TextRenderer

        if self._text_renderer is None:
            self._text_renderer = TextRenderer(renderer)
        with renderer.screen_space():
            for kind, values in self._draw_commands:
                if kind == "text":
                    text, x, y, size, color = values
                    self._text_renderer.draw_text(
                        text,
                        x,
                        y,
                        size=size,
                        color=color,
                    )
                elif kind == "rectangle":
                    x, y, width, height, color = values
                    renderer.draw_rect(x, y, width, height, color)

    def flush_scene_transitions(self) -> None:
        self._ensure_open()
        requests, self._pending_scene_requests = self._pending_scene_requests, []
        for name in requests:
            self.engine.scene_manager.load_scene(name)

    def close(self) -> None:
        if self._closed or self._closing:
            return
        self._closing = True
        errors: list[Exception] = []
        for runtime in tuple(self._runtimes):
            component = getattr(runtime, "_component", None)
            try:
                if component is not None:
                    component._shutdown_runtime()
                else:
                    runtime.invoke("on_destroy")
                    runtime.close()
            except Exception as exc:
                errors.append(exc)
        self._runtimes.clear()
        self._handles.clear()
        self._handles_by_object.clear()
        self._resource_handles.clear()
        self._resource_owners.clear()
        self._sprite_sheets.clear()
        self._compiled.clear()
        self._pending_scene_requests.clear()
        self._draw_commands.clear()
        self._text_renderer = None
        self._closed = True
        if errors:
            raise errors[0]

    def _register_runtime(self, runtime: ScriptRuntime) -> None:
        self._ensure_open()
        self._ensure_not_closing()
        self._runtimes.add(runtime)

    def _unregister_runtime(self, runtime: ScriptRuntime) -> None:
        self._runtimes.discard(runtime)

    def _validate_object(self, game_object: GameObject) -> None:
        if not isinstance(game_object, GameObject) or game_object.destroyed:
            raise EngineError("Game object is invalid or has been destroyed")
        scene = game_object.scene
        if scene is None or self.engine.scene_manager.get_scene(scene.name) is not scene:
            raise EngineError("Game object is not owned by this engine")

    def _ensure_open(self) -> None:
        if self._closed:
            raise EngineError("ScriptManager is closed")

    def _ensure_not_closing(self) -> None:
        if self._closing:
            raise EngineError("ScriptManager is shutting down")
