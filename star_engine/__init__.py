"""STAR Engine: a small 2D game engine foundation."""

from typing import TYPE_CHECKING

__version__ = "1.0.0"
_COMPONENT_MODULES = {
    **dict.fromkeys(
        (
            "AudioFadeOut",
            "AudioOnAction",
            "AudioOnCollision",
            "MusicPlayer",
        ),
        "audio",
    ),
    **dict.fromkeys(
        (
            "Cooldown",
            "DestroyOutOfBounds",
            "ParticleBurstOnAction",
            "SceneTransitionOnAction",
            "TimedDestroy",
            "TimerComponent",
        ),
        "lifecycle",
    ),
    **dict.fromkeys(
        (
            "ClampWithinBounds",
            "DashController",
            "FollowTarget",
            "InputMover",
            "JumpController",
            "LookAtTarget",
            "MouseAim",
            "MouseFollower",
            "MoveToTarget",
            "OscillatePosition",
            "OscillateRotation",
            "RotateOverTime",
            "ScaleOverTime",
            "TeleportOnAction",
            "VelocityMover",
            "WaypointMover",
            "WrapWithinBounds",
        ),
        "movement",
    ),
    **dict.fromkeys(
        (
            "CollisionCounter",
            "CollisionListener",
            "ConstantForce",
            "DamageOnContact",
            "DestroyOnContact",
            "GroundSensor",
            "Health",
            "ImpulseOnAction",
            "Invulnerability",
            "RespawnOnDeath",
            "RespawnPoint",
            "VelocityDamping",
        ),
        "physics",
    ),
    **dict.fromkeys(
        (
            "CameraBounds",
            "CameraFollow",
            "CameraShake",
            "CameraZoomOnAction",
            "DepthFromY",
            "ParallaxLayerComponent",
            "SpriteBlink",
            "SpriteFade",
            "SpritePulse",
            "SpriteTintCycle",
            "TextDisplay",
        ),
        "rendering",
    ),
}
__all__ = [
    "AnimationClip",
    "AnimationComponent",
    "AnimationFrame",
    "AnimationPlayer",
    "AudioChannel",
    "AudioError",
    "AudioEvent",
    "AudioGroup",
    "AudioListener",
    "AudioManager",
    "AudioSettings",
    "AudioSource",
    "Camera2D",
    "Component",
    "Engine",
    "AssetError",
    "AssetManager",
    "EngineEvent",
    "EngineSettings",
    "GameObject",
    "InputEvent",
    "InputManager",
    "ParallaxBackground",
    "ParallaxLayer",
    "BodyType",
    "BoxCollider",
    "CircleCollider",
    "Collider2D",
    "CollisionEvent",
    "CollisionFilter",
    "CollisionPhase",
    "Particle",
    "ParticleConfig",
    "ParticleEmitter",
    "ParticleSystem",
    "ParticleColor",
    "Music",
    "Sound",
    "PhysicsDebugRenderer",
    "PhysicsDiagnostics",
    "PhysicsHit",
    "PhysicsUnits",
    "PhysicsWorld",
    "PolygonCollider",
    "RenderLayer",
    "Scene",
    "SceneManager",
    "ScriptComponent",
    "ScriptError",
    "ScriptManager",
    "ScriptMetrics",
    "ScriptRuntime",
    "EngineProfiler",
    "FrameStatistics",
    "MemorySnapshot",
    "BenchmarkEnvironment",
    "BenchmarkResult",
    "BenchmarkRunner",
    "GameProject",
    "ProjectSettings",
    "ProjectService",
    "ScriptBackend",
    "ScriptBackendRegistry",
    "ScriptContext",
    "ScriptInstance",
    "PythonScriptBackend",
    "PythonScriptError",
    "StarScriptBackend",
    "StarScriptBackend",
    "SpriteComponent",
    "TileMapComponent",
    "SpriteSheet",
    "RigidBody2D",
    "SegmentCollider",
    "TextRenderer",
    "Transform",
    "Vector2",
    "spatial_audio",
    "__version__",
]
__all__.extend(_COMPONENT_MODULES)

if TYPE_CHECKING:
    from .core.engine import Engine
    from .core.events import EngineEvent
    from .core.settings import EngineSettings
    from .audio import (
        AudioChannel,
        AudioError,
        AudioEvent,
        AudioGroup,
        AudioListener,
        AudioManager,
        AudioSettings,
        AudioSource,
        Music,
        Sound,
        spatial_audio,
    )
    from .scene.component import Component
    from .scene.game_object import GameObject
    from .scene.scene import Scene
    from .scene.scene_manager import SceneManager
    from .scene.transform import Transform, Vector2
    from .input.input_manager import InputEvent, InputManager
    from .resources.asset_manager import AssetError, AssetManager
    from .graphics.camera import Camera2D
    from .graphics.sprite import SpriteComponent
    from .graphics.tilemap import TileMapComponent
    from .graphics.sprite_sheet import SpriteSheet
    from .graphics.animation import AnimationClip, AnimationFrame, AnimationPlayer
    from .graphics.animation_component import AnimationComponent
    from .graphics.parallax import ParallaxBackground, ParallaxLayer
    from .graphics.text import TextRenderer
    from .graphics.particles import (
        Particle,
        ParticleColor,
        ParticleConfig,
        ParticleEmitter,
        ParticleSystem,
    )
    from .physics import (
        BodyType,
        BoxCollider,
        CircleCollider,
        Collider2D,
        CollisionEvent,
        CollisionFilter,
        CollisionPhase,
        PhysicsDebugRenderer,
        PhysicsDiagnostics,
        PhysicsHit,
        PhysicsUnits,
        PhysicsWorld,
        PolygonCollider,
        RigidBody2D,
        SegmentCollider,
    )
    from .scene.render_layer import RenderLayer
    from .scripting import (
        ScriptComponent,
        ScriptError,
        ScriptManager,
        ScriptMetrics,
        ScriptRuntime,
    )


def __getattr__(name: str):
    component_module = _COMPONENT_MODULES.get(name)
    if component_module is not None:
        from importlib import import_module

        module = import_module(f"{__name__}.components.{component_module}")
        return getattr(module, name)
    if name in {"GameProject", "ProjectSettings", "ProjectService"}:
        from . import project
        return getattr(project, name)
    if name in {
        "EngineProfiler",
        "FrameStatistics",
        "MemorySnapshot",
        "BenchmarkEnvironment",
        "BenchmarkResult",
        "BenchmarkRunner",
    }:
        from . import performance
        return getattr(performance, name)
    if name in {
        "AudioChannel",
        "AudioError",
        "AudioEvent",
        "AudioGroup",
        "AudioListener",
        "AudioManager",
        "AudioSettings",
        "AudioSource",
        "Music",
        "Sound",
        "spatial_audio",
    }:
        from . import audio

        return getattr(audio, name)
    if name in {"AnimationClip", "AnimationFrame", "AnimationPlayer"}:
        from .graphics.animation import AnimationClip, AnimationFrame, AnimationPlayer
        return {
            "AnimationClip": AnimationClip,
            "AnimationFrame": AnimationFrame,
            "AnimationPlayer": AnimationPlayer,
        }[name]
    if name == "AnimationComponent":
        from .graphics.animation_component import AnimationComponent
        return AnimationComponent
    if name in {"ParallaxBackground", "ParallaxLayer"}:
        from .graphics.parallax import ParallaxBackground, ParallaxLayer
        return {
            "ParallaxBackground": ParallaxBackground,
            "ParallaxLayer": ParallaxLayer,
        }[name]
    if name in {"Particle", "ParticleColor", "ParticleConfig", "ParticleEmitter", "ParticleSystem"}:
        from .graphics.particles import (
            Particle,
            ParticleColor,
            ParticleConfig,
            ParticleEmitter,
            ParticleSystem,
        )
        return {
            "Particle": Particle,
            "ParticleColor": ParticleColor,
            "ParticleConfig": ParticleConfig,
            "ParticleEmitter": ParticleEmitter,
            "ParticleSystem": ParticleSystem,
        }[name]
    if name in {
        "BodyType",
        "BoxCollider",
        "CircleCollider",
        "Collider2D",
        "CollisionEvent",
        "CollisionFilter",
        "CollisionPhase",
        "PhysicsDebugRenderer",
        "PhysicsDiagnostics",
        "PhysicsHit",
        "PhysicsUnits",
        "PhysicsWorld",
        "PolygonCollider",
        "RigidBody2D",
        "SegmentCollider",
    }:
        from . import physics

        return getattr(physics, name)
    if name == "Camera2D":
        from .graphics.camera import Camera2D
        return Camera2D
    if name == "Engine":
        from .core.engine import Engine
        return Engine
    if name == "EngineEvent":
        from .core.events import EngineEvent
        return EngineEvent
    if name == "EngineSettings":
        from .core.settings import EngineSettings
        return EngineSettings
    if name == "Component":
        from .scene.component import Component
        return Component
    if name == "GameObject":
        from .scene.game_object import GameObject
        return GameObject
    if name == "Scene":
        from .scene.scene import Scene
        return Scene
    if name == "SceneManager":
        from .scene.scene_manager import SceneManager
        return SceneManager
    if name == "RenderLayer":
        from .scene.render_layer import RenderLayer
        return RenderLayer
    if name == "Transform":
        from .scene.transform import Transform
        return Transform
    if name == "Vector2":
        from .scene.transform import Vector2
        return Vector2
    if name == "InputEvent":
        from .input.input_manager import InputEvent
        return InputEvent
    if name == "InputManager":
        from .input.input_manager import InputManager
        return InputManager
    if name == "AssetError":
        from .resources.asset_manager import AssetError
        return AssetError
    if name == "AssetManager":
        from .resources.asset_manager import AssetManager
        return AssetManager
    if name == "SpriteComponent":
        from .graphics.sprite import SpriteComponent
        return SpriteComponent
    if name == "TileMapComponent":
        from .graphics.tilemap import TileMapComponent
        return TileMapComponent
    if name == "SpriteSheet":
        from .graphics.sprite_sheet import SpriteSheet
        return SpriteSheet
    if name == "TextRenderer":
        from .graphics.text import TextRenderer
        return TextRenderer
    if name in {
        "ScriptComponent",
        "ScriptError",
        "ScriptManager",
        "ScriptMetrics",
        "ScriptRuntime",
        "ScriptBackend",
        "ScriptBackendRegistry",
        "ScriptContext",
        "ScriptInstance",
        "PythonScriptBackend",
        "PythonScriptError",
    }:
        from . import scripting

        return getattr(scripting, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
