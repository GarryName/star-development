"""STAR Engine's backend-independent 2D physics API."""

from .colliders import (
    BoxCollider,
    CircleCollider,
    Collider2D,
    CollisionFilter,
    PolygonCollider,
    SegmentCollider,
)
from .debug import PhysicsDebugRenderer
from .events import CollisionEvent, CollisionPhase, PhysicsHit
from .rigid_body import BodyType, RigidBody2D
from .units import PhysicsUnits
from .world import PhysicsDiagnostics, PhysicsWorld

__all__ = [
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
]
