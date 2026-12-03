from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import TypeAlias

import pygame

from star_engine.errors import EngineError
from star_engine.graphics.renderer import Renderer
from star_engine.scene.component import Component
from star_engine.scene.transform import Vector2, VectorLike

ParticleColor: TypeAlias = tuple[int, int, int] | tuple[int, int, int, int]
ParticleRecord: TypeAlias = tuple[
    Vector2, float, ParticleColor, float, pygame.Surface | None, float
]


def _number(value: int | float, name: str, *, minimum: float | None = None) -> float:
    if type(value) not in (int, float):
        raise TypeError(f"{name} must be a finite number")
    try:
        converted = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(converted):
        raise ValueError(f"{name} must be finite")
    if minimum is not None and converted < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return converted


def _color(value: ParticleColor, name: str) -> tuple[int, int, int, int]:
    if not isinstance(value, tuple) or len(value) not in (3, 4):
        raise TypeError(f"{name} must be an RGB or RGBA tuple")
    if any(type(channel) is not int or not 0 <= channel <= 255 for channel in value):
        raise ValueError(f"{name} channels must be integers from 0 to 255")
    return (*value, 255) if len(value) == 3 else value


@dataclass(frozen=True, slots=True)
class ParticleConfig:
    """Immutable initial values and variation ranges for emitted particles."""

    emission_rate: float = 10.0
    max_particles: int = 500
    spawn_area: VectorLike = (0.0, 0.0)
    direction: float = -90.0
    direction_variation: float = 0.0
    speed: float = 50.0
    speed_variation: float = 0.0
    acceleration: VectorLike = (0.0, 0.0)
    lifetime: float = 1.0
    lifetime_variation: float = 0.0
    initial_size: float = 4.0
    final_size: float = 0.0
    size_variation: float = 0.0
    initial_color: ParticleColor = (255, 255, 255, 255)
    final_color: ParticleColor = (255, 255, 255, 255)
    color_variation: int = 0
    initial_alpha: int = 255
    final_alpha: int = 0
    rotation: float = 0.0
    angular_velocity: float = 0.0
    texture: pygame.Surface | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "emission_rate", _number(self.emission_rate, "emission_rate", minimum=0))
        if type(self.max_particles) is not int or self.max_particles < 0:
            raise ValueError("max_particles must be a non-negative integer")
        object.__setattr__(self, "spawn_area", Vector2.coerce(self.spawn_area, "spawn_area"))
        if self.spawn_area.x < 0 or self.spawn_area.y < 0:
            raise ValueError("spawn_area dimensions must be non-negative")
        for field in ("direction", "direction_variation", "rotation", "angular_velocity"):
            object.__setattr__(self, field, _number(getattr(self, field), field, minimum=0 if field == "direction_variation" else None))
        for field in ("speed_variation", "lifetime_variation", "size_variation"):
            object.__setattr__(self, field, _number(getattr(self, field), field, minimum=0))
        for field in ("speed", "lifetime", "initial_size", "final_size"):
            object.__setattr__(self, field, _number(getattr(self, field), field, minimum=0))
        if self.lifetime <= 0:
            raise ValueError("lifetime must be greater than zero")
        object.__setattr__(self, "acceleration", Vector2.coerce(self.acceleration, "acceleration"))
        object.__setattr__(self, "initial_color", _color(self.initial_color, "initial_color"))
        object.__setattr__(self, "final_color", _color(self.final_color, "final_color"))
        if type(self.color_variation) is not int or not 0 <= self.color_variation <= 255:
            raise ValueError("color_variation must be an integer from 0 to 255")
        for field in ("initial_alpha", "final_alpha"):
            value = getattr(self, field)
            if type(value) is not int or not 0 <= value <= 255:
                raise ValueError(f"{field} must be an integer from 0 to 255")
        if self.texture is not None and not isinstance(self.texture, pygame.Surface):
            raise TypeError("texture must be a Pygame Surface or None")


@dataclass(slots=True)
class Particle:
    """A lightweight particle record, updated and rendered by ParticleSystem."""

    position: Vector2
    velocity: Vector2
    acceleration: Vector2
    lifetime: float
    initial_size: float
    final_size: float
    rotation: float
    angular_velocity: float
    initial_color: tuple[int, int, int, int]
    final_color: tuple[int, int, int, int]
    initial_alpha: int
    final_alpha: int
    texture: pygame.Surface | None = None
    elapsed: float = 0.0
    emitter: ParticleEmitter | None = None

    @property
    def alive(self) -> bool:
        return self.elapsed < self.lifetime

    @property
    def progress(self) -> float:
        return min(1.0, self.elapsed / self.lifetime)

    @property
    def size(self) -> float:
        amount = self.progress
        return self.initial_size + (self.final_size - self.initial_size) * amount

    @property
    def color(self) -> tuple[int, int, int, int]:
        amount = self.progress
        return tuple(
            round(start + (end - start) * amount)
            for start, end in zip(self.initial_color, self.final_color)
        )

    @property
    def alpha(self) -> int:
        amount = self.progress
        return round(self.initial_alpha + (self.final_alpha - self.initial_alpha) * amount)

    def update(self, delta_time: float) -> None:
        delta_time = _number(delta_time, "delta_time", minimum=0)
        if not self.alive:
            return
        elapsed = min(delta_time, self.lifetime - self.elapsed)
        position, velocity, acceleration = self.position, self.velocity, self.acceleration
        half_delta_squared = 0.5 * elapsed * elapsed
        self.position = Vector2(
            position.x + velocity.x * elapsed + acceleration.x * half_delta_squared,
            position.y + velocity.y * elapsed + acceleration.y * half_delta_squared,
        )
        self.velocity = Vector2(
            velocity.x + acceleration.x * elapsed,
            velocity.y + acceleration.y * elapsed,
        )
        self.rotation += self.angular_velocity * elapsed
        self.elapsed += elapsed

    def render_record(self) -> ParticleRecord:
        color = self.color
        alpha = round(color[3] * self.alpha / 255)
        return (
            self.position,
            self.size,
            (color[0], color[1], color[2], alpha),
            self.rotation,
            self.texture,
            1.0,
        )


class ParticleEmitter:
    """Configurable source of particles managed by a ParticleSystem."""

    def __init__(
        self,
        config: ParticleConfig,
        *,
        position: VectorLike = (0.0, 0.0),
        seed: int | None = None,
        system: ParticleSystem | None = None,
    ) -> None:
        if not isinstance(config, ParticleConfig):
            raise TypeError("config must be a ParticleConfig")
        if seed is not None and type(seed) is not int:
            raise TypeError("seed must be an integer or None")
        self._config = config
        self._position = Vector2.coerce(position, "position")
        self._random = random.Random(seed)
        self._system = system
        self._remainder = 0.0
        self._emitting = False
        self._paused = False
        self._destroyed = False
        self._particle_count = 0

    @property
    def emitting(self) -> bool:
        return self._emitting and not self._paused and not self._destroyed

    @property
    def config(self) -> ParticleConfig:
        return self._config

    @property
    def position(self) -> Vector2:
        return self._position

    @position.setter
    def position(self, value: VectorLike) -> None:
        self._position = Vector2.coerce(value, "position")

    @property
    def paused(self) -> bool:
        return self._paused

    @property
    def destroyed(self) -> bool:
        return self._destroyed

    @property
    def particle_count(self) -> int:
        return self._particle_count

    def start(self) -> None:
        self._ensure_alive()
        self._emitting = True
        self._paused = False

    def stop(self) -> None:
        self._emitting = False
        self._remainder = 0.0

    def pause(self) -> None:
        self._ensure_alive()
        self._paused = True

    def resume(self) -> None:
        self._ensure_alive()
        self._paused = False

    def burst(self, count: int) -> int:
        self._ensure_alive()
        if type(count) is not int or count < 0:
            raise ValueError("burst count must be a non-negative integer")
        if self._system is None:
            raise EngineError("Particle emitter is not attached to a ParticleSystem")
        emitted = 0
        for _ in range(count):
            if self._system._spawn(self):
                emitted += 1
            else:
                break
        return emitted

    def destroy(self, *, clear_particles: bool = False) -> None:
        if type(clear_particles) is not bool:
            raise TypeError("clear_particles must be a boolean")
        if self._destroyed:
            return
        self._destroyed = True
        self._emitting = False
        self._paused = False
        self._remainder = 0.0
        if self._system is not None:
            self._system._remove_emitter(self, clear_particles=clear_particles)
            self._system = None

    def _emit(self, delta_time: float) -> None:
        if not self.emitting or self.config.emission_rate == 0 or self._system is None:
            return
        capacity = min(
            self.config.max_particles - self._particle_count,
            self._system.max_particles - self._system.particle_count,
        )
        if capacity <= 0:
            self._remainder = 0.0
            return
        self._remainder += delta_time * self.config.emission_rate
        count = min(int(self._remainder), capacity)
        self._remainder -= count
        for _ in range(count):
            if not self._system._spawn(self):
                self._remainder = 0.0
                break

    def _ensure_alive(self) -> None:
        if self._destroyed:
            raise EngineError("Particle emitter has been destroyed")


class ParticleSystem(Component):
    """A single component that efficiently owns and renders many particles."""

    def __init__(self, *, max_particles: int = 5000, max_delta_time: float = 0.1) -> None:
        super().__init__()
        if type(max_particles) is not int or max_particles < 0:
            raise ValueError("max_particles must be a non-negative integer")
        max_delta_time = _number(max_delta_time, "max_delta_time", minimum=0)
        if max_delta_time == 0:
            raise ValueError("max_delta_time must be greater than zero")
        self._max_particles = max_particles
        self._max_delta_time = max_delta_time
        self._particles: list[Particle] = []
        self._free_particles: list[Particle] = []
        self._emitters: list[ParticleEmitter] = []

    @property
    def max_particles(self) -> int:
        return self._max_particles

    @max_particles.setter
    def max_particles(self, value: int) -> None:
        if type(value) is not int or value < 0:
            raise ValueError("max_particles must be a non-negative integer")
        self._max_particles = value

    @property
    def max_delta_time(self) -> float:
        return self._max_delta_time

    @max_delta_time.setter
    def max_delta_time(self, value: int | float) -> None:
        value = _number(value, "max_delta_time", minimum=0)
        if value == 0:
            raise ValueError("max_delta_time must be greater than zero")
        self._max_delta_time = value

    @property
    def particles(self) -> tuple[Particle, ...]:
        return tuple(self._particles)

    @property
    def emitters(self) -> tuple[ParticleEmitter, ...]:
        return tuple(self._emitters)

    @property
    def particle_count(self) -> int:
        return len(self._particles)

    def add_emitter(
        self,
        config: ParticleConfig,
        *,
        position: VectorLike = (0.0, 0.0),
        seed: int | None = None,
        emitting: bool = False,
    ) -> ParticleEmitter:
        if type(emitting) is not bool:
            raise TypeError("emitting must be a boolean")
        emitter = ParticleEmitter(config, position=position, seed=seed, system=self)
        self._emitters.append(emitter)
        if emitting:
            emitter.start()
        return emitter

    def burst(self, config: ParticleConfig, count: int, *, seed: int | None = None) -> int:
        emitter = self.add_emitter(config, seed=seed)
        try:
            return emitter.burst(count)
        finally:
            emitter.destroy()

    def clear(self) -> None:
        for particle in self._particles:
            if particle.emitter is not None:
                particle.emitter._particle_count -= 1
        self._free_particles.extend(self._particles)
        self._particles.clear()

    def on_update(self, delta_time: float) -> None:
        elapsed = min(_number(delta_time, "delta_time", minimum=0), self.max_delta_time)
        write_index = 0
        for particle in self._particles:
            particle.update(elapsed)
            if particle.alive:
                self._particles[write_index] = particle
                write_index += 1
            else:
                if particle.emitter is not None:
                    particle.emitter._particle_count -= 1
                particle.elapsed = 0.0
                particle.emitter = None
                self._free_particles.append(particle)
        del self._particles[write_index:]
        for emitter in self._emitters:
            emitter._emit(elapsed)

    def on_render(self, renderer: Renderer) -> None:
        if self._particles:
            renderer.draw_particles(particle.render_record() for particle in self._particles)

    def on_destroy(self) -> None:
        for emitter in tuple(self._emitters):
            emitter._destroyed = True
            emitter._emitting = False
            emitter._system = None
            emitter._particle_count = 0
        self._emitters.clear()
        self._particles.clear()

    def _spawn(self, emitter: ParticleEmitter) -> bool:
        if (
            len(self._particles) >= self.max_particles
            or emitter._particle_count >= emitter.config.max_particles
        ):
            return False
        config = emitter.config
        rng = emitter._random
        origin = emitter.position
        if self._game_object is not None:
            origin = self.game_object.transform.world_position + origin
        area = config.spawn_area
        position = Vector2(
            origin.x + rng.uniform(-area.x / 2, area.x / 2),
            origin.y + rng.uniform(-area.y / 2, area.y / 2),
        )
        direction = math.radians(
            config.direction + rng.uniform(-config.direction_variation, config.direction_variation)
        )
        speed = max(0.0, config.speed + rng.uniform(-config.speed_variation, config.speed_variation))
        lifetime = max(
            0.001,
            config.lifetime + rng.uniform(-config.lifetime_variation, config.lifetime_variation),
        )
        size = max(
            0.0,
            config.initial_size + rng.uniform(-config.size_variation, config.size_variation),
        )
        start_color = self._vary_color(config.initial_color, config.color_variation, rng)
        velocity = Vector2(math.cos(direction) * speed, math.sin(direction) * speed)
        if self._free_particles:
            particle = self._free_particles.pop()
            particle.position = position
            particle.velocity = velocity
            particle.acceleration = config.acceleration
            particle.lifetime = lifetime
            particle.initial_size = size
            particle.final_size = config.final_size
            particle.rotation = config.rotation
            particle.angular_velocity = config.angular_velocity
            particle.initial_color = start_color
            particle.final_color = config.final_color
            particle.initial_alpha = config.initial_alpha
            particle.final_alpha = config.final_alpha
            particle.texture = config.texture
            particle.elapsed = 0.0
            particle.emitter = emitter
        else:
            particle = Particle(
                position=position,
                velocity=velocity,
                acceleration=config.acceleration,
                lifetime=lifetime,
                initial_size=size,
                final_size=config.final_size,
                rotation=config.rotation,
                angular_velocity=config.angular_velocity,
                initial_color=start_color,
                final_color=config.final_color,
                initial_alpha=config.initial_alpha,
                final_alpha=config.final_alpha,
                texture=config.texture,
                emitter=emitter,
            )
        self._particles.append(particle)
        emitter._particle_count += 1
        return True

    def _remove_emitter(self, emitter: ParticleEmitter, *, clear_particles: bool) -> None:
        if emitter in self._emitters:
            self._emitters.remove(emitter)
        if clear_particles:
            self._particles[:] = [particle for particle in self._particles if particle.emitter is not emitter]
            emitter._particle_count = 0

    @staticmethod
    def _vary_color(color: tuple[int, int, int, int], amount: int, rng: random.Random):
        if amount == 0:
            return color
        return tuple(
            min(255, max(0, channel + rng.randint(-amount, amount)))
            for channel in color[:3]
        ) + (color[3],)
