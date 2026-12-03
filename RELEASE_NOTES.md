# STAR v1.0 Release Notes

STAR v1.0 combines the STAR Language interpreter, STAR Engine and STAR Studio.

## Included

- STAR Language CLI and interpreter.
- Controlled STAR scripting.
- Optional trusted Python scripting backend.
- Shared project model and CLI project workflows.
- STAR Studio application shell and core panels.
- Pygame/Pymunk 2D engine.
- Profiling and benchmark infrastructure.
- Windows executable packaging support.

## Current release limitations

- STAR Studio is a desktop shell; live scene object editing, gizmos and a live
  Pygame viewport are not included.
- Python scripting is trusted code and not sandboxed.
- Exported projects require final clean-Windows visual/audio/save verification.

## Trust and security

Python scripts execute with normal Python process privileges and are not
sandboxed. Open only trusted third-party projects. STAR scripts remain
project-confined and use validated engine handles.
