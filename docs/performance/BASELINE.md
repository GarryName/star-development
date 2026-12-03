# STAR Engine V0.9a Baseline

## Baseline status

V0.8 project creation/export systems are not present in the inspected project.
This baseline therefore measures the current V0.7.0 implementation; V0.9
development continues without claiming V0.8 functionality. The actual code
package now reports engine version 0.9.0 while completing staged
optimisations.

## Environment

- Windows 11
- AMD64
- Python 3.14.7
- Pygame CE 2.5.8
- Pymunk 7.4.0
- Resolution: 800x600
- Target FPS: 60
- Headless SDL dummy video driver

## Object-update baseline

This scenario updates a scene containing only empty game objects and clears a
surface. It excludes Pygame display flipping and is suitable as an object/update
baseline, not as a complete graphical benchmark.

| Objects | Average | Median | P95 | P99 | Worst | Repetitions |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0.116 ms | 0.104 ms | 0.147 ms | 0.147 ms | 0.147 ms | 5 |
| 500 | 0.330 ms | 0.330 ms | 0.331 ms | 0.331 ms | 0.331 ms | 5 |
| 1,000 | 0.551 ms | 0.544 ms | 0.577 ms | 0.577 ms | 0.577 ms | 5 |

The values vary with system scheduling and are not guaranteed FPS targets.
Run `python examples/engine/performance_benchmark.py` to repeat the baseline.

Machine-readable output is saved to [BASELINE.json](BASELINE.json).

## Post-optimisation repeat

The same benchmark was repeated after adding bounded transformed-sprite
caching, camera culling, component lookup caches and particle reuse:

| Objects | Average | Median | P95 | P99 | Worst |
|---:|---:|---:|---:|---:|---:|
| 100 | 0.104 ms | 0.103 ms | 0.106 ms | 0.106 ms | 0.106 ms |
| 500 | 0.338 ms | 0.338 ms | 0.339 ms | 0.339 ms | 0.339 ms |
| 1,000 | 0.618 ms | 0.615 ms | 0.632 ms | 0.632 ms | 0.632 ms |

The 100-object result improved, while the 500/1,000-object repeats are
measurement-noise or scheduling-limited comparisons rather than a claimed
improvement. The baseline operation has little work, so component/render caches
do not necessarily improve synthetic empty-object updates.

## Instrumentation

The opt-in `EngineProfiler` reports frame FPS/percentiles, named section times,
and memory/resource counts. It is disabled by default. Pass
`profiling=True` to `Engine(...)` to enable it.
