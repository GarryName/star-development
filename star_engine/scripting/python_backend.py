from __future__ import annotations

from pathlib import Path
import traceback
import types
from typing import Callable

from star_engine.errors import EngineError
from star_engine.scripting.backend import ScriptBackend, ScriptContext, ScriptInstance
from star_engine.scripting.engine_api import EngineBindings
from star_engine.scripting.errors import ScriptError


class PythonScriptError(ScriptError):
    pass


class PythonScriptInstance(ScriptInstance):
    def __init__(self, context: ScriptContext, module: types.ModuleType) -> None:
        self.context = context
        self.module = module
        self.closed = False

    def invoke(self, action: str, *arguments: object, required: bool = False) -> object:
        if self.closed:
            raise PythonScriptError(f"Python script runtime is closed: {self.context.source_path}")
        callback = getattr(self.module, action, None)
        if callback is None:
            if required:
                raise PythonScriptError(f"Python action {action!r} is not defined")
            return None
        if not callable(callback):
            raise PythonScriptError(f"{action!r} exists but is not callable")
        try:
            return callback(*arguments)
        except Exception as exc:
            raise self._convert_error(exc) from exc

    def has_action(self, name: str) -> bool:
        return callable(getattr(self.module, name, None))

    def reload(self) -> None:
        if self.closed:
            raise PythonScriptError("Cannot reload a closed Python script runtime")
        PythonScriptBackend.reload_instance(self)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True

    def _convert_error(self, exc: BaseException) -> PythonScriptError:
        traceback_text = traceback.format_exc()
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno if exc.__traceback__ else 1
        return PythonScriptError(
            f"{self.context.source_path}:{line}:1: {type(exc).__name__}: {exc}\n{traceback_text}"
        )


class PythonScriptBackend(ScriptBackend):
    """Trusted Python execution backend. Python scripts are not sandboxed."""

    @property
    def extension(self) -> str:
        return ".py"

    def check(self, context: ScriptContext) -> None:
        source = self._read_source(context)
        compile(source, str(context.source_path), "exec")

    def load(self, context: ScriptContext) -> ScriptInstance:
        source = self._read_source(context)
        module = types.ModuleType(context.source_path.stem)
        module.__file__ = str(context.source_path)
        manager = context.engine.scripting
        module.engine = context.engine
        module.owner = context.owner
        module.project_root = context.project_root

        api = EngineBindings(manager, context.owner)
        host = types.SimpleNamespace()
        module.host = host
        action_maps = {
            "game": (("self", "_self"), ("create_object", "_create_object"), ("destroy_object", "_destroy_object"), ("find_object", "_find_object"), ("find_objects", "_find_objects"), ("add_script", "_add_script"), ("call", "_call_script"), ("set_active", "_set_active"), ("is_active", "_is_active"), ("name", "_name")),
            "transform": (("position", "_position"), ("set_position", "_set_position"), ("set_world_position", "_set_world_position"), ("move", "_move"), ("rotation", "_rotation"), ("set_rotation", "_set_rotation"), ("set_world_rotation", "_set_world_rotation"), ("rotate", "_rotate"), ("scale", "_scale"), ("set_scale", "_set_scale"), ("set_world_scale", "_set_world_scale")),
            "scene": (("active_name", "_active_scene_name"), ("create", "_create_scene"), ("switch", "_switch_scene"), ("create_layer", "_create_layer")),
            "graphics": (("set_sprite", "_set_sprite"), ("set_visible", "_set_sprite_visible"), ("set_opacity", "_set_sprite_opacity"), ("set_tint", "_set_sprite_tint"), ("draw_text", "_draw_text"), ("draw_rectangle", "_draw_rectangle"), ("set_layer", "_set_layer"), ("add_animation", "_add_animation"), ("play_animation", "_play_animation"), ("animation_state", "_animation_state")),
            "camera": (("position", "_camera_position"), ("set_position", "_camera_set_position"), ("move", "_camera_move"), ("set_zoom", "_camera_set_zoom"), ("follow", "_camera_follow"), ("stop_following", "_camera_stop_following")),
            "input": (("is_key_down", "_key_down"), ("was_key_pressed", "_key_pressed"), ("was_key_released", "_key_released"), ("mouse_position", "_mouse_position"), ("is_mouse_button_down", "_mouse_button_down"), ("was_mouse_button_pressed", "_mouse_button_pressed"), ("was_mouse_button_released", "_mouse_button_released"), ("mouse_wheel", "_mouse_wheel")),
            "physics": (("add_body", "_add_body"), ("add_box_collider", "_add_box_collider"), ("add_circle_collider", "_add_circle_collider"), ("apply_force", "_apply_force"), ("apply_impulse", "_apply_impulse"), ("velocity", "_velocity"), ("set_velocity", "_set_velocity"), ("set_gravity", "_set_gravity"), ("set_enabled", "_physics_enabled"), ("raycast", "_raycast")),
            "audio": (("play_sound", "_play_sound"), ("play_positional_sound", "_play_positional_sound"), ("stop_sound", "_stop_sound"), ("play_music", "_play_music"), ("transition_music", "_transition_music"), ("stop_music", "_stop_music"), ("pause_music", "_pause_music"), ("resume_music", "_resume_music"), ("set_sound_volume", "_set_sound_volume"), ("set_master_volume", "_set_master_volume"), ("set_resource_volume", "_set_resource_volume"), ("set_music_volume", "_set_music_volume"), ("fade_music", "_fade_music"), ("create_group", "_create_audio_group"), ("set_group_volume", "_set_group_volume"), ("mute_group", "_mute_group")),
            "particles": (("create_emitter", "_create_emitter"), ("start", "_emitter_start"), ("stop", "_emitter_stop"), ("burst", "_emitter_burst"), ("destroy", "_emitter_destroy")),
        }
        for name, actions in action_maps.items():
            namespace = types.SimpleNamespace()
            for action, method_name in actions:
                implementation = getattr(api, method_name)

                def make_action(callback):
                    def invoke(*args):
                        return callback(list(args))
                    return invoke

                setattr(namespace, action, make_action(implementation))
            setattr(host, name, namespace)
        try:
            exec(compile(source, str(context.source_path), "exec"), module.__dict__)
        except Exception as exc:
            line = traceback.extract_tb(exc.__traceback__)[-1].lineno if exc.__traceback__ else 1
            raise PythonScriptError(
                f"{context.source_path}:{line}:1: {type(exc).__name__}: {exc}"
            ) from exc
        return PythonScriptInstance(context, module)

    @staticmethod
    def reload_instance(instance: PythonScriptInstance) -> None:
        context = instance.context
        try:
            callback = getattr(instance.module, "on_destroy", None)
            if callable(callback):
                callback()
        except Exception as exc:
            raise instance._convert_error(exc) from exc
        replacement = PythonScriptBackend().load(context)
        instance.module = replacement.module
        instance.closed = False

    @staticmethod
    def _read_source(context: ScriptContext) -> str:
        try:
            return context.source_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PythonScriptError(f"Could not read Python script {context.source_path}: {exc}") from exc
