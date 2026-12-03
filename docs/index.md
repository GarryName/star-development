# STAR Technologies v1.0

Build games and applications with the English-like [STAR Language](language/index.md),
the 2D [STAR Engine](engine/index.md), or the graphical [STAR Studio](studio/index.md).

## Quick start

```powershell
python -m pip install -e ".[engine,studio]"
star-engine create MyGame
star-engine run MyGame
star-studio MyGame
```

Create and run a STAR program:

```star
remember name as "STAR"
show "Hello, " + name
```
