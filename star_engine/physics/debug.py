from __future__ import annotations

from typing import TYPE_CHECKING

from star_engine.scene.transform import Vector2

if TYPE_CHECKING:
    from star_engine.graphics.renderer import Renderer
    from star_engine.physics.world import PhysicsWorld


class PhysicsDebugRenderer:
    """Draw physics shapes and contacts without changing renderer state."""

    def __init__(self, world: PhysicsWorld, *, enabled: bool = True) -> None:
        if type(enabled) is not bool:
            raise TypeError("enabled must be a boolean")
        self.world = world
        self.enabled = enabled

    def render(self, renderer: Renderer) -> None:
        if not self.enabled:
            return
        world = self.world
        pymunk = world._pymunk
        for shape, collider in tuple(world._shape_colliders.items()):
            if (
                shape not in world._space.shapes
                or collider._game_object is None
                or collider.game_object.destroyed
            ):
                continue
            body = shape.body
            if isinstance(shape, pymunk.Circle):
                center = world.units.to_engine_position(body.local_to_world(shape.offset))
                radius = world.units.to_engine_length(shape.radius)
                renderer.draw_ellipse(
                    center.x - radius,
                    center.y - radius,
                    radius * 2,
                    radius * 2,
                    (90, 225, 160, 220) if collider.sensor else (255, 190, 80, 230),
                    outline_width=1,
                )
                renderer.draw_circle(center.x, center.y, 2, (255, 255, 255, 230))
            elif isinstance(shape, pymunk.Segment):
                start = world.units.to_engine_position(body.local_to_world(shape.a))
                end = world.units.to_engine_position(body.local_to_world(shape.b))
                color = (90, 225, 160, 220) if collider.sensor else (255, 190, 80, 230)
                renderer.draw_line((start.x, start.y), (end.x, end.y), color, 2)
                if shape.radius > 0:
                    radius = world.units.to_engine_length(shape.radius)
                    renderer.draw_circle(start.x, start.y, radius, color, width=1)
                    renderer.draw_circle(end.x, end.y, radius, color, width=1)
            else:
                vertices = [
                    world.units.to_engine_position(body.local_to_world(vertex))
                    for vertex in shape.get_vertices()
                ]
                color = (90, 225, 160, 220) if collider.sensor else (255, 190, 80, 230)
                renderer.draw_polygon(
                    [(point.x, point.y) for point in vertices],
                    color,
                    outline_width=1,
                )
            game_object = collider.game_object
            position = game_object.transform.world_position
            renderer.draw_circle(position.x, position.y, 2, (255, 255, 255, 255))

        for event in world._last_contacts:
            for point in event.contact_points:
                renderer.draw_circle(point.x, point.y, 3, (255, 60, 80, 255))
                normal_end = point + event.normal * 18
                renderer.draw_line(
                    (point.x, point.y),
                    (normal_end.x, normal_end.y),
                    (255, 60, 80, 230),
                    2,
                )
        if world.bounds is not None:
            x, y, width, height = world.bounds
            renderer.draw_outline_rect(x, y, width, height, (100, 160, 255, 200))
