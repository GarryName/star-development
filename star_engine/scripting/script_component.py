from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from star_engine.physics.events import CollisionEvent, CollisionPhase
from star_engine.scene.component import Component
from star_engine.scripting.errors import ScriptError
from star_engine.scripting.script_runtime import ScriptRuntime
from star_engine.errors import EngineError

if TYPE_CHECKING:
    from star_engine.scripting.script_manager import ScriptManager


class ScriptComponent(Component):
    """Runs a project-confined STAR script through the existing interpreter."""

    allow_multiple = True

    def __init__(
        self,
        manager: ScriptManager,
        script_path: str | Path,
    ) -> None:
        super().__init__()
        from star_engine.scripting.script_manager import ScriptManager

        if not isinstance(manager, ScriptManager):
            raise TypeError("manager must be a ScriptManager")
        self.manager = manager
        self.script_path = script_path
        self.runtime: ScriptRuntime | None = None
        self._shutdown = False
        self._physics_world = None
        self._physics_subscriptions: list[int] = []

    def on_create(self) -> None:
        if str(self.script_path).casefold().endswith(".py"):
            from star_engine.scripting.backend import ScriptContext
            from star_engine.scripting.python_backend import PythonScriptBackend
            root = self.manager.project_root
            candidate = (root / self.script_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError as exc:
                raise EngineError("Python script path escapes project root") from exc
            if not candidate.is_file():
                raise EngineError(f"Python script does not exist: {candidate}")
            self.runtime = PythonScriptBackend().load(
                ScriptContext(self.manager.engine, self.game_object, root, candidate)
            )
        else:
            self.runtime = self.manager.load(self.script_path, owner=self.game_object)
        self.runtime._component = self
        self.runtime.invoke("on_create")

    @property
    def editable_fields(self) -> dict[str, object]:
        """STAR top-level data exposed for an Inspector or other editor."""
        if not isinstance(self.runtime, ScriptRuntime):
            return {}
        return self.runtime.public_variables

    def set_editable_field(self, name: str, value: object) -> None:
        if not isinstance(self.runtime, ScriptRuntime):
            raise ScriptError("Editable fields are available after a STAR script has loaded")
        self.runtime.set_public_variable(name, value)

    def on_start(self) -> None:
        if self.runtime is not None:
            self.runtime.invoke("on_start")
        self._ensure_physics_subscriptions()

    def on_update(self, delta_time: float) -> None:
        if self.runtime is not None:
            self.runtime.invoke("on_update", delta_time)
        self._ensure_physics_subscriptions()

    def on_scene_load(self) -> None:
        self._ensure_physics_subscriptions()

    def on_scene_unload(self) -> None:
        self._unsubscribe_physics()

    def reload(self) -> None:
        if self._shutdown or self._destroyed:
            raise ScriptError("A destroyed script component cannot be reloaded")
        self._unsubscribe_physics()
        if self.runtime is None:
            self.runtime = self._load_runtime(reload=True)
            self.runtime._component = self
            self.runtime.invoke("on_create")
            if self._started:
                self.runtime.invoke("on_start")
            self._ensure_physics_subscriptions()
            return
        previous = self.runtime
        self.runtime = None
        try:
            previous.invoke("on_destroy")
        finally:
            previous.close()
        self.runtime = self._load_runtime(reload=True)
        self.runtime._component = self
        self.runtime.invoke("on_create")
        if self._started:
            self.runtime.invoke("on_start")
        self._ensure_physics_subscriptions()

    def on_destroy(self) -> None:
        self._shutdown_runtime()

    def _load_runtime(self, *, reload: bool = False):
        if str(self.script_path).casefold().endswith(".py"):
            from star_engine.scripting.backend import ScriptContext
            from star_engine.scripting.python_backend import PythonScriptBackend
            root = self.manager.project_root
            candidate = (root / self.script_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError as exc:
                raise EngineError("Python script path escapes project root") from exc
            if not candidate.is_file():
                raise EngineError(f"Python script does not exist: {candidate}")
            return PythonScriptBackend().load(
                ScriptContext(self.manager.engine, self.game_object, root, candidate)
            )
        return self.manager.load(
            self.script_path,
            owner=self.game_object,
            reload=reload,
        )

    def _shutdown_runtime(self) -> None:
        if self._shutdown:
            return
        self._shutdown = True
        self._unsubscribe_physics()
        runtime = self.runtime
        self.runtime = None
        if runtime is not None:
            try:
                runtime.invoke("on_destroy")
            finally:
                runtime.close()

    def _ensure_physics_subscriptions(self) -> None:
        if self._destroyed:
            return
        scene = self.game_object.scene
        if scene is None or not scene.loaded or not scene.has_physics_world:
            return
        world = scene.physics_world
        if world is self._physics_world:
            return
        self._unsubscribe_physics()
        self._physics_world = world
        runtime = self.runtime
        if runtime is None:
            return
        if runtime.has_action("on_fixed_update"):
            self._physics_subscriptions.append(
                world.subscribe_fixed_update(self._on_fixed_update)
            )
        collision_phases = (
            (
                CollisionPhase.BEGIN,
                CollisionPhase.STAY,
                CollisionPhase.SEPARATE,
            )
            if runtime.has_action("on_collision")
            else ()
        )
        trigger_phases = ()
        if runtime.has_action("on_trigger_enter"):
            trigger_phases += (CollisionPhase.TRIGGER_ENTER,)
        if runtime.has_action("on_trigger_exit"):
            trigger_phases += (CollisionPhase.TRIGGER_EXIT,)
        for phase in collision_phases + trigger_phases:
            self._physics_subscriptions.append(
                world.subscribe(phase, self._on_collision_event)
            )

    def _unsubscribe_physics(self) -> None:
        world = self._physics_world
        self._physics_world = None
        if world is not None:
            for token in self._physics_subscriptions:
                world.unsubscribe(token)
        self._physics_subscriptions.clear()

    def _on_fixed_update(self, delta_time: float) -> None:
        if self.runtime is not None and not self._destroyed and self.enabled:
            self.runtime.invoke("on_fixed_update", delta_time)

    def _on_collision_event(self, event: CollisionEvent) -> None:
        if (
            self.runtime is None
            or self._destroyed
            or not self.enabled
            or not self.game_object.active_in_hierarchy
        ):
            return
        game_object = self.game_object
        if event.object_a_id == game_object.id:
            other_id = event.object_b_id
        elif event.object_b_id == game_object.id:
            other_id = event.object_a_id
        else:
            return
        other = game_object.scene.get_object(other_id) if game_object.scene is not None else None
        other_handle = (
            self.manager.handle_for(other)
            if other is not None and not other.destroyed
            else None
        )
        data = {
            "phase": event.phase.value,
            "other": other_handle,
            "normal": [event.normal.x, event.normal.y],
            "impulse": [event.impulse.x, event.impulse.y],
            "contact_points": [
                [point.x, point.y] for point in event.contact_points
            ],
            "is_sensor": event.is_sensor,
        }
        if event.phase in (CollisionPhase.TRIGGER_ENTER, CollisionPhase.TRIGGER_EXIT):
            action = {
                CollisionPhase.TRIGGER_ENTER: "on_trigger_enter",
                CollisionPhase.TRIGGER_EXIT: "on_trigger_exit",
            }[event.phase]
        else:
            action = "on_collision"
        self.runtime.invoke(action, data)
