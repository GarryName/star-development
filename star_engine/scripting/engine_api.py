from __future__ import annotations

import math
from typing import TYPE_CHECKING

from star_language.host import HostAPI, NativeAction

from star_engine.errors import EngineError
from star_engine.graphics.animation import AnimationClip, AnimationPlayer
from star_engine.graphics.animation_component import AnimationComponent
from star_engine.graphics.camera import Camera2D
from star_engine.graphics.particles import ParticleConfig, ParticleEmitter, ParticleSystem
from star_engine.graphics.sprite import SpriteComponent
from star_engine.physics.colliders import BoxCollider, CircleCollider
from star_engine.physics.rigid_body import BodyType, RigidBody2D
from star_engine.scene.game_object import GameObject
from star_engine.scene.transform import Vector2

if TYPE_CHECKING:
    from star_engine.scripting.script_manager import ScriptManager


class EngineBindings:
    """Registers a script's STAR-value-only access to its owning engine."""

    def __init__(
        self,
        manager: ScriptManager,
        owner: GameObject | None,
    ) -> None:
        self._manager = manager
        self._engine = manager.engine
        self._owner = owner

    def register(self, host_api: HostAPI) -> None:
        host_api.register_module(
            "game",
            {
                "self": NativeAction(self._self, 0, 0),
                "create_object": NativeAction(self._create_object, 1, 2),
                "destroy_object": NativeAction(self._destroy_object, 1, 1),
                "find_object": NativeAction(self._find_object, 1, 1),
                "find_objects": NativeAction(self._find_objects, 1, 1),
                "add_script": NativeAction(self._add_script, 2, 2),
                "call": NativeAction(self._call_script, 2, 3),
                "set_active": NativeAction(self._set_active, 2, 2),
                "is_active": NativeAction(self._is_active, 1, 1),
                "name": NativeAction(self._name, 1, 1),
            },
        )
        host_api.register_module(
            "transform",
            {
                "position": NativeAction(self._position, 1, 2),
                "set_position": NativeAction(self._set_position, 3, 3),
                "set_world_position": NativeAction(self._set_world_position, 3, 3),
                "move": NativeAction(self._move, 3, 3),
                "rotation": NativeAction(self._rotation, 1, 2),
                "set_rotation": NativeAction(self._set_rotation, 2, 2),
                "set_world_rotation": NativeAction(self._set_world_rotation, 2, 2),
                "rotate": NativeAction(self._rotate, 2, 2),
                "scale": NativeAction(self._scale, 1, 2),
                "set_scale": NativeAction(self._set_scale, 2, 3),
                "set_world_scale": NativeAction(self._set_world_scale, 3, 3),
            },
        )
        host_api.register_module(
            "scene",
            {
                "active_name": NativeAction(self._active_scene_name, 0, 0),
                "create": NativeAction(self._create_scene, 1, 1),
                "switch": NativeAction(self._switch_scene, 1, 1),
                "create_layer": NativeAction(self._create_layer, 2, 2),
            },
        )
        host_api.register_module(
            "graphics",
            {
                "set_sprite": NativeAction(self._set_sprite, 2, 2),
                "set_visible": NativeAction(self._set_sprite_visible, 2, 2),
                "set_opacity": NativeAction(self._set_sprite_opacity, 2, 2),
                "set_tint": NativeAction(self._set_sprite_tint, 2, 2),
                "draw_text": NativeAction(self._draw_text, 4, 5),
                "draw_rectangle": NativeAction(self._draw_rectangle, 5, 5),
                "set_layer": NativeAction(self._set_layer, 2, 2),
                "add_animation": NativeAction(self._add_animation, 8, 8),
                "play_animation": NativeAction(self._play_animation, 2, 3),
                "animation_state": NativeAction(self._animation_state, 1, 1),
            },
        )
        host_api.register_module(
            "camera",
            {
                "position": NativeAction(self._camera_position, 0, 0),
                "set_position": NativeAction(self._camera_set_position, 2, 2),
                "move": NativeAction(self._camera_move, 2, 2),
                "set_zoom": NativeAction(self._camera_set_zoom, 1, 1),
                "follow": NativeAction(self._camera_follow, 1, 2),
                "stop_following": NativeAction(self._camera_stop_following, 0, 0),
            },
        )
        host_api.register_module(
            "input",
            {
                "is_key_down": NativeAction(self._key_down, 1, 1),
                "was_key_pressed": NativeAction(self._key_pressed, 1, 1),
                "was_key_released": NativeAction(self._key_released, 1, 1),
                "mouse_position": NativeAction(self._mouse_position, 0, 0),
                "is_mouse_button_down": NativeAction(self._mouse_button_down, 1, 1),
                "was_mouse_button_pressed": NativeAction(self._mouse_button_pressed, 1, 1),
                "was_mouse_button_released": NativeAction(self._mouse_button_released, 1, 1),
                "mouse_wheel": NativeAction(self._mouse_wheel, 0, 0),
            },
        )
        host_api.register_module(
            "physics",
            {
                "add_body": NativeAction(self._add_body, 1, 3),
                "add_box_collider": NativeAction(self._add_box_collider, 3, 4),
                "add_circle_collider": NativeAction(self._add_circle_collider, 2, 3),
                "apply_force": NativeAction(self._apply_force, 3, 3),
                "apply_impulse": NativeAction(self._apply_impulse, 3, 3),
                "velocity": NativeAction(self._velocity, 1, 1),
                "set_velocity": NativeAction(self._set_velocity, 3, 3),
                "set_gravity": NativeAction(self._set_gravity, 2, 2),
                "set_enabled": NativeAction(self._physics_enabled, 1, 1),
                "raycast": NativeAction(self._raycast, 4, 4),
            },
        )
        host_api.register_module(
            "audio",
            {
                "play_sound": NativeAction(self._play_sound, 1, 3),
                "play_positional_sound": NativeAction(self._play_positional_sound, 4, 4),
                "stop_sound": NativeAction(self._stop_sound, 1, 1),
                "play_music": NativeAction(self._play_music, 1, 3),
                "transition_music": NativeAction(self._transition_music, 2, 3),
                "stop_music": NativeAction(self._stop_music, 0, 1),
                "pause_music": NativeAction(self._pause_music, 0, 0),
                "resume_music": NativeAction(self._resume_music, 0, 0),
                "set_sound_volume": NativeAction(self._set_sound_volume, 1, 1),
                "set_master_volume": NativeAction(self._set_master_volume, 1, 1),
                "set_resource_volume": NativeAction(self._set_resource_volume, 2, 2),
                "set_music_volume": NativeAction(self._set_music_volume, 1, 1),
                "fade_music": NativeAction(self._fade_music, 1, 1),
                "create_group": NativeAction(self._create_audio_group, 1, 1),
                "set_group_volume": NativeAction(self._set_group_volume, 2, 2),
                "mute_group": NativeAction(self._mute_group, 1, 1),
            },
        )
        host_api.register_module(
            "particles",
            {
                "create_emitter": NativeAction(self._create_emitter, 7, 7),
                "start": NativeAction(self._emitter_start, 1, 1),
                "stop": NativeAction(self._emitter_stop, 1, 1),
                "burst": NativeAction(self._emitter_burst, 2, 2),
                "destroy": NativeAction(self._emitter_destroy, 1, 1),
            },
        )

    def _self(self, _args: list[object]) -> str:
        if self._owner is None:
            raise EngineError("This script is not attached to a game object")
        return self._manager.handle_for(self._owner)

    def _create_object(self, args: list[object]) -> str:
        name = self._string(args[0], "object name")
        scene = (
            self._engine.scene_manager.get_scene(self._string(args[1], "scene name"))
            if len(args) == 2
            else self._current_scene()
        )
        if scene is None:
            raise EngineError("Unknown scene")
        return self._manager.handle_for(scene.create_object(name))

    def _destroy_object(self, args: list[object]) -> bool:
        game_object = self._manager.resolve_handle(args[0])
        scene = game_object.scene
        if scene is None:
            raise EngineError("Cannot destroy an object that is not in a scene")
        self._manager.release_owner_resources(game_object)
        scene.destroy_object(game_object, recursive=True)
        return True

    def _find_object(self, args: list[object]) -> str | None:
        identifier = self._string(args[0], "object identifier")
        for scene in self._engine.scene_manager.scenes:
            game_object = scene.get_object(identifier)
            if game_object is not None:
                return self._manager.handle_for(game_object)
        return None

    def _find_objects(self, args: list[object]) -> list[str]:
        name = self._string(args[0], "object name")
        return [
            self._manager.handle_for(game_object)
            for scene in self._engine.scene_manager.scenes
            for game_object in scene.find_objects(name)
        ]

    def _add_script(self, args: list[object]) -> bool:
        from star_engine.scripting.script_component import ScriptComponent

        game_object = self._manager.resolve_handle(args[0])
        path = self._string(args[1], "script path")
        game_object.add_component(ScriptComponent(self._manager, path))
        return True

    def _call_script(self, args: list[object]) -> object:
        from star_engine.scripting.script_component import ScriptComponent

        game_object = self._manager.resolve_handle(args[0])
        action = self._string(args[1], "action name")
        arguments = args[2] if len(args) == 3 else []
        if type(arguments) is not list:
            raise TypeError("action arguments must be a list")
        for component in game_object.get_components(ScriptComponent):
            runtime = component.runtime
            if runtime is not None and runtime.has_action(action):
                return runtime.invoke(action, *arguments, required=True)
        raise EngineError(f"Game object has no script action {action!r}")

    def _set_active(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        active = self._boolean(args[1], "active")
        game_object.active = active

    def _is_active(self, args: list[object]) -> bool:
        return self._manager.resolve_handle(args[0]).active_in_hierarchy

    def _name(self, args: list[object]) -> str:
        return self._manager.resolve_handle(args[0]).name

    def _position(self, args: list[object]) -> list[float]:
        game_object = self._manager.resolve_handle(args[0])
        world = self._boolean(args[1], "world position") if len(args) == 2 else False
        position = (
            game_object.transform.world_position
            if world
            else game_object.transform.position
        )
        return [position.x, position.y]

    def _set_position(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        x, y = self._number(args[1], "x"), self._number(args[2], "y")
        game_object.transform.position = Vector2(x, y)

    def _set_world_position(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        x, y = self._number(args[1], "x"), self._number(args[2], "y")
        game_object.transform.world_position = Vector2(x, y)

    def _move(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        x, y = self._number(args[1], "x offset"), self._number(args[2], "y offset")
        game_object.transform.translate(x, y)

    def _rotation(self, args: list[object]) -> float:
        game_object = self._manager.resolve_handle(args[0])
        world = self._boolean(args[1], "world rotation") if len(args) == 2 else False
        return (
            game_object.transform.world_rotation
            if world
            else game_object.transform.rotation
        )

    def _set_rotation(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        game_object.transform.rotation = self._number(args[1], "rotation")

    def _set_world_rotation(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        game_object.transform.world_rotation = self._number(args[1], "rotation")

    def _rotate(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        game_object.transform.rotate(self._number(args[1], "rotation offset"))

    def _scale(self, args: list[object]) -> list[float]:
        game_object = self._manager.resolve_handle(args[0])
        world = self._boolean(args[1], "world scale") if len(args) == 2 else False
        scale = game_object.transform.world_scale if world else game_object.transform.scale
        return [scale.x, scale.y]

    def _set_scale(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        x = self._number(args[1], "x scale")
        y = self._number(args[2], "y scale") if len(args) == 3 else x
        game_object.transform.scale = Vector2(x, y)

    def _set_world_scale(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        game_object.transform.world_scale = Vector2(
            self._number(args[1], "x scale"),
            self._number(args[2], "y scale"),
        )

    def _active_scene_name(self, _args: list[object]) -> str | None:
        try:
            return self._current_scene().name
        except EngineError:
            return None

    def _create_scene(self, args: list[object]) -> str:
        return self._engine.scene_manager.create_scene(
            self._string(args[0], "scene name")
        ).name

    def _switch_scene(self, args: list[object]) -> None:
        self._manager.request_scene(self._string(args[0], "scene name"))

    def _set_sprite(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        path = self._string(args[1], "sprite path")
        sprite = game_object.get_component(SpriteComponent)
        if sprite is None:
            game_object.add_component(SpriteComponent(self._engine.assets, path))
        else:
            image = self._engine.assets.load_image(path)
            sprite.image_path = path
            sprite.set_image(image)

    def _sprite(self, handle: object) -> SpriteComponent:
        sprite = self._manager.resolve_handle(handle).get_component(SpriteComponent)
        if sprite is None:
            raise EngineError("Game object has no SpriteComponent")
        return sprite

    def _set_sprite_visible(self, args: list[object]) -> None:
        self._sprite(args[0]).visible = self._boolean(args[1], "visible")

    def _set_sprite_opacity(self, args: list[object]) -> None:
        self._sprite(args[0]).opacity = self._number(args[1], "opacity")

    def _set_sprite_tint(self, args: list[object]) -> None:
        color = args[1]
        if color is None:
            self._sprite(args[0]).tint = None
            return
        self._sprite(args[0]).tint = self._color(color, "tint")

    def _draw_text(self, args: list[object]) -> None:
        text = self._string(args[0], "text")
        x, y = self._number(args[1], "text x"), self._number(args[2], "text y")
        size = self._integer(args[3], "font size")
        if size < 1:
            raise ValueError("font size must be a positive integer")
        self._screen_coordinate(x, "text x")
        self._screen_coordinate(y, "text y")
        color = self._color(args[4], "text color") if len(args) == 5 else (255, 255, 255)
        self._manager.queue_draw("text", (text, x, y, size, color))

    def _draw_rectangle(self, args: list[object]) -> None:
        x, y = self._number(args[0], "rectangle x"), self._number(args[1], "rectangle y")
        width, height = self._number(args[2], "rectangle width"), self._number(args[3], "rectangle height")
        self._screen_coordinate(x, "rectangle x")
        self._screen_coordinate(y, "rectangle y")
        self._screen_coordinate(width, "rectangle width")
        self._screen_coordinate(height, "rectangle height")
        if width <= 0 or height <= 0:
            raise ValueError("rectangle width and height must be positive")
        color = self._color(args[4], "rectangle color")
        self._manager.queue_draw("rectangle", (x, y, width, height, color))

    def _set_layer(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        layer = self._string(args[1], "render layer")
        if game_object.scene is None:
            raise EngineError("Game object is not in a scene")
        game_object.scene.get_layer(layer)
        game_object.layer = layer

    def _create_layer(self, args: list[object]) -> str:
        scene = self._require_active_scene()
        identifier = self._string(args[0], "render layer")
        order = self._integer(args[1], "render layer order")
        return scene.create_layer(identifier, order).identifier

    def _add_animation(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        name = self._string(args[1], "animation name")
        path = self._string(args[2], "sprite sheet path")
        frame_width = self._integer(args[3], "frame width")
        frame_height = self._integer(args[4], "frame height")
        frames = args[5]
        if type(frames) is not list or not frames:
            raise TypeError("animation frames must be a non-empty list of frame indices")
        frame_indices = [self._integer(value, "frame index") for value in frames]
        duration = self._number(args[6], "frame duration")
        loop = self._boolean(args[7], "loop")
        sheet = self._manager.sprite_sheet(path, frame_width, frame_height)
        component = game_object.get_component(AnimationComponent)
        if component is None:
            if game_object.get_component(SpriteComponent) is None:
                game_object.add_component(SpriteComponent(self._engine.assets, path))
            player = AnimationPlayer(sheet)
            component = game_object.add_component(AnimationComponent(player))
        elif component.player.sprite_sheet is not sheet:
            raise EngineError("All animations on one object must use the same sprite sheet")
        component.player.add_clip(
            AnimationClip(name, frame_indices, frame_duration=duration, loop=loop)
        )

    def _play_animation(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        component = game_object.get_component(AnimationComponent)
        if component is None:
            raise EngineError("Game object has no AnimationComponent")
        restart = self._boolean(args[2], "restart") if len(args) == 3 else False
        component.player.play(self._string(args[1], "animation name"), restart=restart)

    def _animation_state(self, args: list[object]) -> dict[str, object]:
        component = self._manager.resolve_handle(args[0]).get_component(AnimationComponent)
        if component is None:
            raise EngineError("Game object has no AnimationComponent")
        player = component.player
        return {
            "animation": player.current_animation,
            "frame": player.frame_index,
            "playing": player.is_playing,
            "finished": player.is_finished,
        }

    def _active_camera(self) -> Camera2D:
        scene = self._require_active_scene()
        if scene.camera is None:
            scene.camera = Camera2D()
        return scene.camera

    def _camera_position(self, _args: list[object]) -> list[float]:
        position = self._active_camera().position
        return [position.x, position.y]

    def _camera_set_position(self, args: list[object]) -> None:
        self._active_camera().position = Vector2(
            self._number(args[0], "camera x"),
            self._number(args[1], "camera y"),
        )

    def _camera_move(self, args: list[object]) -> None:
        self._active_camera().move(
            (self._number(args[0], "camera x offset"), self._number(args[1], "camera y offset"))
        )

    def _camera_set_zoom(self, args: list[object]) -> None:
        self._active_camera().zoom = self._number(args[0], "camera zoom")

    def _camera_follow(self, args: list[object]) -> None:
        target = self._manager.resolve_handle(args[0])
        smoothing = self._number(args[1], "camera follow smoothing") if len(args) == 2 else None
        self._active_camera().follow(target, smoothing=smoothing)

    def _camera_stop_following(self, _args: list[object]) -> None:
        self._active_camera().follow(None)

    def _key_down(self, args: list[object]) -> bool:
        return self._engine.input.is_key_down(self._string(args[0], "key"))

    def _key_pressed(self, args: list[object]) -> bool:
        return self._engine.input.was_key_pressed(self._string(args[0], "key"))

    def _key_released(self, args: list[object]) -> bool:
        return self._engine.input.was_key_released(self._string(args[0], "key"))

    def _mouse_position(self, _args: list[object]) -> list[int]:
        return list(self._engine.input.mouse_position)

    def _mouse_button_down(self, args: list[object]) -> bool:
        return self._engine.input.is_mouse_button_down(self._integer(args[0], "mouse button"))

    def _mouse_button_pressed(self, args: list[object]) -> bool:
        return self._engine.input.was_mouse_button_pressed(self._integer(args[0], "mouse button"))

    def _mouse_button_released(self, args: list[object]) -> bool:
        return self._engine.input.was_mouse_button_released(self._integer(args[0], "mouse button"))

    def _mouse_wheel(self, _args: list[object]) -> list[int]:
        return list(self._engine.input.mouse_wheel)

    def _add_body(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        body_type = self._string(args[1], "body type") if len(args) >= 2 else "dynamic"
        mass = self._number(args[2], "mass") if len(args) == 3 else 1.0
        if game_object.get_component(RigidBody2D) is not None:
            raise EngineError("Game object already has a RigidBody2D")
        game_object.add_component(RigidBody2D(BodyType(body_type), mass=mass))

    def _add_box_collider(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        width, height = self._number(args[1], "collider width"), self._number(args[2], "collider height")
        sensor = self._boolean(args[3], "sensor") if len(args) == 4 else False
        game_object.add_component(BoxCollider((width, height), sensor=sensor))

    def _add_circle_collider(self, args: list[object]) -> None:
        game_object = self._manager.resolve_handle(args[0])
        radius = self._number(args[1], "collider radius")
        sensor = self._boolean(args[2], "sensor") if len(args) == 3 else False
        game_object.add_component(CircleCollider(radius, sensor=sensor))

    def _body(self, handle: object) -> RigidBody2D:
        body = self._manager.resolve_handle(handle).get_component(RigidBody2D)
        if body is None:
            raise EngineError("Game object has no RigidBody2D")
        return body

    def _apply_force(self, args: list[object]) -> None:
        self._body(args[0]).apply_force(
            (self._number(args[1], "force x"), self._number(args[2], "force y"))
        )

    def _apply_impulse(self, args: list[object]) -> None:
        self._body(args[0]).apply_impulse(
            (self._number(args[1], "impulse x"), self._number(args[2], "impulse y"))
        )

    def _velocity(self, args: list[object]) -> list[float]:
        velocity = self._body(args[0]).velocity
        return [velocity.x, velocity.y]

    def _set_velocity(self, args: list[object]) -> None:
        self._body(args[0]).velocity = Vector2(
            self._number(args[1], "velocity x"),
            self._number(args[2], "velocity y"),
        )

    def _physics_world(self):
        return self._require_active_scene().physics_world

    def _set_gravity(self, args: list[object]) -> None:
        self._physics_world().gravity = Vector2(
            self._number(args[0], "gravity x"),
            self._number(args[1], "gravity y"),
        )

    def _physics_enabled(self, args: list[object]) -> None:
        self._physics_world().enabled = self._boolean(args[0], "physics enabled")

    def _raycast(self, args: list[object]) -> list[dict[str, object]]:
        scene = self._require_active_scene()
        hits = scene.physics_world.raycast(
            (self._number(args[0], "ray start x"), self._number(args[1], "ray start y")),
            (self._number(args[2], "ray end x"), self._number(args[3], "ray end y")),
        )
        return [
            {
                "object": self._manager.handle_for(game_object),
                "point": [hit.point.x, hit.point.y],
                "normal": [hit.normal.x, hit.normal.y],
                "distance": hit.distance,
                "fraction": hit.fraction,
            }
            for hit in hits
            if (game_object := scene.get_object(hit.object_id)) is not None
        ]

    def _play_sound(self, args: list[object]) -> bool:
        path = self._string(args[0], "sound path")
        loops = self._integer(args[1], "sound loops") if len(args) >= 2 else 0
        group_name = self._string(args[2], "audio group") if len(args) == 3 else None
        sound = self._engine.audio.load_sound(path)
        if group_name is not None:
            sound.group = self._engine.audio.create_group(group_name)
        return self._engine.audio.play_sound(sound, loops=loops) is not None

    def _play_positional_sound(self, args: list[object]) -> bool:
        sound = self._engine.audio.load_sound(self._string(args[0], "sound path"))
        position = (self._number(args[1], "source x"), self._number(args[2], "source y"))
        maximum_distance = self._number(args[3], "maximum distance")
        return self._engine.audio.play_sound(
            sound,
            position=position,
            max_distance=maximum_distance,
        ) is not None

    def _stop_sound(self, args: list[object]) -> None:
        sound = self._engine.audio.load_sound(self._string(args[0], "sound path"))
        self._engine.audio.stop_sound(sound)

    def _play_music(self, args: list[object]) -> None:
        path = self._string(args[0], "music path")
        loop = self._boolean(args[1], "loop") if len(args) >= 2 else True
        fade = self._integer(args[2], "music fade duration") if len(args) == 3 else 0
        self._engine.audio.play_music(path, loops=-1 if loop else 0, fade_ms=fade)

    def _transition_music(self, args: list[object]) -> None:
        path = self._string(args[0], "music path")
        fade_out = self._integer(args[1], "music fade-out duration")
        fade_in = self._integer(args[2], "music fade-in duration") if len(args) == 3 else fade_out
        self._engine.audio.transition_music(
            path,
            fade_ms=fade_out,
            fade_in_ms=fade_in,
        )

    def _stop_music(self, args: list[object]) -> None:
        fade = self._integer(args[0], "fade duration") if args else 0
        self._engine.audio.stop_music(fade_ms=fade)

    def _pause_music(self, _args: list[object]) -> None:
        self._engine.audio.pause_music()

    def _resume_music(self, _args: list[object]) -> None:
        self._engine.audio.resume_music()

    def _set_sound_volume(self, args: list[object]) -> None:
        self._engine.audio.sound_volume = self._number(args[0], "sound volume")

    def _set_master_volume(self, args: list[object]) -> None:
        self._engine.audio.master_volume = self._number(args[0], "master volume")

    def _set_resource_volume(self, args: list[object]) -> None:
        sound = self._engine.audio.load_sound(self._string(args[0], "sound path"))
        sound.volume = self._number(args[1], "sound volume")

    def _set_music_volume(self, args: list[object]) -> None:
        self._engine.audio.music_volume = self._number(args[0], "music volume")

    def _fade_music(self, args: list[object]) -> None:
        self._engine.audio.fadeout_music(self._integer(args[0], "fade duration"))

    def _create_audio_group(self, args: list[object]) -> str:
        return self._engine.audio.create_group(self._string(args[0], "audio group")).name

    def _set_group_volume(self, args: list[object]) -> None:
        group = self._engine.audio.get_group(self._string(args[0], "audio group"))
        if group is None:
            raise EngineError("Unknown audio group")
        group.volume = self._number(args[1], "group volume")

    def _mute_group(self, args: list[object]) -> None:
        group = self._engine.audio.get_group(self._string(args[0], "audio group"))
        if group is None:
            raise EngineError("Unknown audio group")
        group.set_muted(not group.muted)

    def _create_emitter(self, args: list[object]) -> str:
        game_object = self._manager.resolve_handle(args[0])
        rate = self._number(args[1], "emission rate")
        max_particles = self._integer(args[2], "maximum particles")
        speed = self._number(args[3], "particle speed")
        lifetime = self._number(args[4], "particle lifetime")
        color = self._color(args[5], "particle color")
        alpha = color[3] if len(color) == 4 else 255
        size = self._number(args[6], "particle size")
        system = game_object.get_component(ParticleSystem)
        if system is None:
            system = game_object.add_component(ParticleSystem())
        config = ParticleConfig(
            emission_rate=rate,
            max_particles=max_particles,
            speed=speed,
            lifetime=lifetime,
            initial_size=size,
            final_size=size,
            initial_color=color,
            final_color=color,
            initial_alpha=alpha,
            final_alpha=alpha,
        )
        emitter = system.add_emitter(config, position=game_object.transform.world_position)
        return self._manager.resource_handle(emitter, owner=game_object)

    def _emitter(self, handle: object) -> ParticleEmitter:
        return self._manager.resolve_resource(handle, ParticleEmitter)

    def _emitter_start(self, args: list[object]) -> None:
        self._emitter(args[0]).start()

    def _emitter_stop(self, args: list[object]) -> None:
        self._emitter(args[0]).stop()

    def _emitter_burst(self, args: list[object]) -> int:
        return self._emitter(args[0]).burst(self._integer(args[1], "particle count"))

    def _emitter_destroy(self, args: list[object]) -> None:
        handle = args[0]
        emitter = self._emitter(handle)
        emitter.destroy()
        self._manager.release_resource(handle, emitter)

    def _require_active_scene(self):
        return self._current_scene()

    def _current_scene(self):
        if self._owner is not None:
            scene = self._owner.scene
            if (
                scene is not None
                and self._engine.scene_manager.get_scene(scene.name) is scene
            ):
                return scene
        scene = self._engine.scene_manager.active_scene
        if scene is None:
            raise EngineError("There is no active scene")
        return scene

    @staticmethod
    def _string(value: object, name: str) -> str:
        if type(value) is not str:
            raise TypeError(f"{name} must be a string")
        return value

    @staticmethod
    def _boolean(value: object, name: str) -> bool:
        if type(value) is not bool:
            raise TypeError(f"{name} must be a boolean")
        return value

    @staticmethod
    def _number(value: object, name: str) -> float:
        if type(value) not in (int, float):
            raise TypeError(f"{name} must be a number")
        result = float(value)
        if not math.isfinite(result):
            raise ValueError(f"{name} must be finite")
        return result

    @staticmethod
    def _integer(value: object, name: str) -> int:
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        return value

    @staticmethod
    def _color(value: object, name: str) -> tuple[int, ...]:
        if type(value) is not list or len(value) not in (3, 4):
            raise TypeError(f"{name} must be a three- or four-item color list")
        if any(type(channel) is not int or not 0 <= channel <= 255 for channel in value):
            raise ValueError(f"{name} channels must be integers from 0 to 255")
        return tuple(value)

    @staticmethod
    def _screen_coordinate(value: float, name: str) -> None:
        rounded = round(value)
        if not -(1 << 31) <= rounded < (1 << 31):
            raise ValueError(f"{name} must fit a signed 32-bit integer")
