"""Repeatable headless particle-update benchmark; no window or image assets needed."""

from time import perf_counter

from star_engine import ParticleConfig, ParticleSystem


def main() -> None:
    particle_count = 3000
    frames = 120
    system = ParticleSystem(max_particles=particle_count)
    system.burst(
        ParticleConfig(max_particles=particle_count, lifetime=30, speed=40),
        particle_count,
        seed=7,
    )
    started = perf_counter()
    for _ in range(frames):
        system.on_update(1 / 60)
    elapsed = perf_counter() - started
    updates = particle_count * frames
    print(
        f"{system.particle_count} particles; {frames} frames; {updates:,} particle updates; "
        f"{elapsed:.3f}s; {updates / elapsed:,.0f} particle updates/s"
    )


if __name__ == "__main__":
    main()
