"""Interactive STAR Engine 2D physics playground."""

from pathlib import Path
import math

from star_engine import (
    BodyType,
    BoxCollider,
    CircleCollider,
    Component,
    Engine,
    EngineSettings,
    PhysicsWorld,
    RigidBody2D,
    Scene,
    SegmentCollider,
    TextRenderer,
)
from star_engine.graphics.renderer import Renderer


class MovingPlatform(Component):
    def __init__(self, body: RigidBody2D, speed: float = 65) -> None:
        super().__init__()
        self.body = body
        self.speed = speed
        self.direction = 1

    def on_update(self, delta_time: float) -> None:
        position = self.body.position
        x, y = position.x, position.y
        if x > 710:
            self.direction = -1
        elif x < 530:
            self.direction = 1
        self.body.velocity = (self.direction * self.speed, 0)


class PlaygroundController(Component):
    def __init__(self, engine: Engine, scene: Scene, world: PhysicsWorld) -> None:
        super().__init__()
        self.engine = engine
        self.scene = scene
        self.world = world
        self.spawned_ids: list[str] = []
        self.spawn_index = 0
        self.debug_enabled = True
        self.latest_event = "No contacts yet"
        self.event_count = 0
        self._subscriptions: list[int] = []

    def on_start(self) -> None:
        self._subscriptions.extend(
            (
                self.world.subscribe("collision_begin", self._on_collision),
                self.world.subscribe("trigger_enter", self._on_trigger),
            )
        )

    def on_destroy(self) -> None:
        for token in self._subscriptions:
            self.world.unsubscribe(token)
        self._subscriptions.clear()

    def on_update(self, delta_time: float) -> None:
        input_manager = self.engine.input
        if input_manager.was_action_pressed("spawn_box") or input_manager.was_mouse_button_pressed(1):
            self._spawn_box()
        if input_manager.was_action_pressed("spawn_circle") or input_manager.was_mouse_button_pressed(3):
            self._spawn_circle()
        if input_manager.was_action_pressed("remove"):
            self._remove_last()
        if input_manager.was_action_pressed("toggle_debug"):
            self.debug_enabled = not self.debug_enabled
        if input_manager.was_action_pressed("pause"):
            self.world.enabled = not self.world.enabled
        if input_manager.was_action_pressed("kick"):
            for identifier in tuple(self.spawned_ids):
                obj = self.scene.get_object(identifier)
                if obj is not None:
                    body = obj.get_component(RigidBody2D)
                    if body is not None and body.body_type is BodyType.DYNAMIC:
                        body.apply_impulse((0, -180))
        if input_manager.is_key_down("up"):
            self.world.gravity = (self.world.gravity.x, max(0, self.world.gravity.y - 600 * delta_time))
        if input_manager.is_key_down("down"):
            self.world.gravity = (self.world.gravity.x, self.world.gravity.y + 600 * delta_time)

    def on_render(self, renderer: Renderer) -> None:
        if self.debug_enabled:
            self.world.debug_render(renderer)

    def _spawn_box(self) -> None:
        self.spawn_index += 1
        friction = (0.15, 0.6, 1.0)[self.spawn_index % 3]
        object_id = f"spawned-box-{self.spawn_index}"
        obj = self.scene.create_object(object_id)
        obj.transform.position = self.engine.input.mouse_position
        body = obj.add_component(RigidBody2D(mass=1.2))
        obj.add_component(BoxCollider((32, 32), friction=friction, restitution=0.25))
        body.apply_impulse((math.sin(self.spawn_index) * 55, -25))
        self.spawned_ids.append(obj.id)
        self._trim_spawned()

    def _spawn_circle(self) -> None:
        self.spawn_index += 1
        object_id = f"spawned-circle-{self.spawn_index}"
        obj = self.scene.create_object(object_id)
        obj.transform.position = self.engine.input.mouse_position
        body = obj.add_component(RigidBody2D(mass=0.8))
        obj.add_component(
            CircleCollider(16, friction=0.4, restitution=0.75)
        )
        body.apply_impulse((math.cos(self.spawn_index) * 40, -40))
        self.spawned_ids.append(obj.id)
        self._trim_spawned()

    def _remove_last(self) -> None:
        while self.spawned_ids:
            identifier = self.spawned_ids.pop()
            obj = self.scene.get_object(identifier)
            if obj is not None:
                self.scene.destroy_object(obj)
                break

    def _trim_spawned(self) -> None:
        while len(self.spawned_ids) > 160:
            identifier = self.spawned_ids.pop(0)
            obj = self.scene.get_object(identifier)
            if obj is not None:
                self.scene.destroy_object(obj)

    def _on_collision(self, event) -> None:
        self.event_count += 1
        self.latest_event = "Collision begin"

    def _on_trigger(self, event) -> None:
        self.event_count += 1
        self.latest_event = "Trigger entered"


def build_playground(engine: Engine) -> tuple[Scene, PlaygroundController]:
    scene = engine.scene_manager.create_scene("physics-playground")
    world = scene.physics_world
    world.gravity = (0, 900)
    world.frequency = 60
    world.max_substeps = 8
    world.max_frame_time = 0.2
    world.bounds = (8, 8, 944, 624)

    def make_static(name: str, position, collider: Component) -> None:
        obj = scene.create_object(name)
        obj.transform.position = position
        obj.add_component(RigidBody2D(BodyType.STATIC))
        obj.add_component(collider)

    make_static("ground", (480, 610), BoxCollider((940, 28), friction=0.9))
    make_static("high-friction-platform", (165, 490), BoxCollider((210, 22), friction=1.0))
    make_static("low-friction-platform", (790, 490), BoxCollider((210, 22), friction=0.05))
    make_static(
        "slope",
        (465, 390),
        SegmentCollider((-155, 55), (155, -55), radius=5, friction=0.75),
    )
    make_static(
        "trigger-zone",
        (820, 390),
        CircleCollider(52, sensor=True, collision_filter=None),
    )

    moving = scene.create_object("kinematic-platform")
    moving.transform.position = (620, 535)
    moving_body = moving.add_component(
        RigidBody2D(BodyType.KINEMATIC, velocity=(65, 0))
    )
    moving.add_component(BoxCollider((130, 16), friction=0.8))
    moving.add_component(MovingPlatform(moving_body))

    for index in range(8):
        x = 120 + (index % 4) * 42
        y = 55 + (index // 4) * 36
        obj = scene.create_object(f"starter-box-{index}")
        obj.transform.position = (x, y)
        obj.add_component(RigidBody2D(mass=1 + (index % 3) * 0.4))
        obj.add_component(
            BoxCollider(
                (32, 32),
                friction=(0.15, 0.6, 1.0)[index % 3],
                restitution=0.15 + (index % 3) * 0.25,
            )
        )

    for index in range(5):
        obj = scene.create_object(f"starter-circle-{index}")
        obj.transform.position = (590 + index * 36, 90)
        obj.add_component(RigidBody2D(mass=0.75))
        obj.add_component(CircleCollider(16, friction=0.35, restitution=0.85))

    controller = PlaygroundController(engine, scene, world)
    scene.create_object("playground-controller").add_component(controller)
    return scene, controller


def main(*, max_frames: int | None = None) -> None:
    with Engine(
        EngineSettings(
            title="STAR Engine - Physics Playground",
            width=960,
            height=640,
            background=(18, 24, 36),
        ),
        project_root=Path(__file__).resolve().parents[2],
    ) as engine:
        for action, key in (
            ("spawn_box", "1"),
            ("spawn_circle", "2"),
            ("remove", "x"),
            ("toggle_debug", "g"),
            ("pause", "p"),
            ("kick", "space"),
        ):
            engine.input.bind_action(action, key)
        scene, controller = build_playground(engine)
        engine.scene_manager.load_scene(scene)
        text = TextRenderer(engine.renderer)

        def draw_overlay(renderer: Renderer) -> None:
            renderer.draw_rect(8, 8, 430, 108, (8, 14, 24, 220))
            text.draw_text("STAR Engine Physics Playground", 18, 14, size=22)
            text.draw_text("1/Left click: box | 2/Right click: circle | X: remove", 18, 48, size=15)
            text.draw_text("G: debug shapes | P: pause | Space: impulse | Up/Down: gravity", 18, 73, size=14)
            diagnostics = scene.physics_world.diagnostics
            text.draw_text(
                f"Bodies {diagnostics.active_bodies} | Substeps {diagnostics.substeps} | "
                f"Physics {diagnostics.update_seconds * 1000:.2f} ms | "
                f"Events {controller.event_count} ({controller.latest_event})",
                18,
                94,
                size=13,
            )

        print("Spawn boxes/circles with 1/2 or mouse clicks; press G for debug, P to pause.")
        engine.run(draw=draw_overlay, max_frames=max_frames)


if __name__ == "__main__":
    main()
