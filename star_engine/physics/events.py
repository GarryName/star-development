from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from star_engine.scene.transform import Vector2


class CollisionPhase(str, Enum):
    BEGIN = "collision_begin"
    STAY = "collision_stay"
    SEPARATE = "collision_separate"
    TRIGGER_ENTER = "trigger_enter"
    TRIGGER_STAY = "trigger_stay"
    TRIGGER_EXIT = "trigger_exit"


@dataclass(frozen=True, slots=True)
class CollisionEvent:
    phase: CollisionPhase
    object_a_id: str
    object_b_id: str
    collider_a_id: str
    collider_b_id: str
    normal: Vector2
    contact_points: tuple[Vector2, ...] = ()
    impulse: Vector2 = Vector2()
    is_sensor: bool = False


@dataclass(frozen=True, slots=True)
class PhysicsHit:
    object_id: str
    collider_id: str
    point: Vector2
    normal: Vector2
    distance: float = 0.0
    fraction: float = 0.0
