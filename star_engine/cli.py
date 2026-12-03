import argparse
from pathlib import Path
import sys

from star_engine import __version__
from star_engine.errors import EngineError


def _run_demo() -> None:
    from star_engine.core.engine import Engine
    from star_engine.core.settings import EngineSettings

    size = 40
    x = 120.0
    y = 160.0
    velocity_x = 230.0
    velocity_y = 170.0

    def update(delta_time: float) -> None:
        nonlocal x, y, velocity_x, velocity_y
        x += velocity_x * delta_time
        y += velocity_y * delta_time
        if x < 0 or x + size > 800:
            velocity_x = -velocity_x
            x = max(0, min(x, 800 - size))
        if y < 0 or y + size > 600:
            velocity_y = -velocity_y
            y = max(0, min(y, 600 - size))

    def draw(renderer) -> None:
        renderer.draw_rect(x, y, size, size, (75, 190, 255))

    with Engine(EngineSettings(title="STAR Engine - Moving Shape")) as engine:
        engine.run(update=update, draw=draw)


def _run_audio_check() -> None:
    from pathlib import Path

    import pygame

    from star_engine.audio.audio_manager import AudioManager
    from star_engine.core.settings import EngineSettings
    from star_engine.resources.asset_manager import AssetManager

    audio = AudioManager(
        AssetManager(Path.cwd()),
        EngineSettings().audio,
    )
    try:
        audio.initialize()
        specification = pygame.mixer.get_init()
        print(
            "STAR Engine audio backend ready: "
            f"{specification[0]} Hz, {specification[1]} bit, {specification[2]} channel(s)"
        )
    finally:
        audio.close()


def _run_script(script: str, project_root: str | None, max_frames: int | None) -> None:
    from star_engine.core.engine import Engine
    from star_engine.core.settings import EngineSettings
    from star_engine.scripting.script_component import ScriptComponent

    if max_frames is not None and max_frames < 0:
        raise EngineError("Maximum frames must be a non-negative integer")
    source_path = Path(script).expanduser().resolve()
    if source_path.is_dir():
        from star_engine.project import GameProject
        project = GameProject.open(source_path)
        errors = project.check()
        if errors:
            raise EngineError("Project check failed: " + "; ".join(errors))
        source_path = project.root / project.settings.entry_script
    root = Path(project_root).expanduser().resolve() if project_root else source_path.parent
    try:
        relative_script = source_path.relative_to(root)
    except ValueError as exc:
        raise EngineError("STAR script must be located inside the selected project root") from exc
    with Engine(
        EngineSettings(title=f"STAR Engine - {source_path.stem}"),
        project_root=root,
    ) as engine:
        scene = engine.scene_manager.create_scene("main")
        entry = scene.create_object("script-entry")
        entry.add_component(ScriptComponent(engine.scripting, relative_script))
        engine.scene_manager.load_scene(scene)
        engine.run(max_frames=max_frames)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="star-engine", description="Run the STAR Engine.")
    parser.add_argument("--version", action="version", version=f"STAR Engine {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("demo", help="Open the moving-shape engine demonstration")
    commands.add_parser("audio-check", help="Initialize and verify the Pygame CE audio backend")
    run = commands.add_parser("run", help="Run a STAR Engine project script")
    run.add_argument("script", help="Project .st entry script")
    run.add_argument("--project-root", help="Project directory; defaults to the script's directory")
    run.add_argument("--max-frames", type=int, help=argparse.SUPPRESS)
    create = commands.add_parser("create", help="Create a STAR Engine project")
    create.add_argument("name")
    create.add_argument("--path", help="Project directory")
    create.add_argument("--language", choices=("star", "python"), default="star")
    check = commands.add_parser("check", help="Validate a STAR Engine project")
    check.add_argument("project")
    build = commands.add_parser("build", help="Export a STAR Engine project")
    build.add_argument("project")
    build.add_argument("--output")
    clean = commands.add_parser("clean", help="Remove project build outputs")
    clean.add_argument("project")
    project_run = commands.add_parser("project-run", help=argparse.SUPPRESS)
    project_run.add_argument("project")
    project_run.add_argument("--max-frames", type=int, help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command in (None, "demo"):
        try:
            _run_demo()
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
        except ModuleNotFoundError as exc:
            if exc.name != "pygame":
                raise
            print(
                'star-engine: pygame-ce is required; install with "python -m pip install -e .[engine]"',
                file=sys.stderr,
            )
            return 1
    elif args.command == "audio-check":
        try:
            _run_audio_check()
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
        except ModuleNotFoundError as exc:
            if exc.name != "pygame":
                raise
            print(
                'star-engine: pygame-ce is required; install with "python -m pip install -e .[engine]"',
                file=sys.stderr,
            )
            return 1
    elif args.command == "run":
        try:
            _run_script(args.script, args.project_root, args.max_frames)
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
        except ModuleNotFoundError as exc:
            if exc.name != "pygame":
                raise
            print(
                'star-engine: pygame-ce is required; install with "python -m pip install -e .[engine]"',
                file=sys.stderr,
            )
            return 1
    elif args.command == "create":
        from star_engine.project import ProjectService
        if args.path:
            specified = Path(args.path).expanduser().resolve()
            target = (
                specified / args.name
                if specified.exists() and any(specified.iterdir())
                else specified
            )
        else:
            target = Path.cwd() / args.name
        try:
            project = ProjectService().create(
                target,
                name=args.name,
                scripting_language=args.language,
            )
            print(project.root)
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
    elif args.command in ("check", "project-run"):
        from star_engine.project import GameProject
        try:
            project = GameProject.open(args.project)
            errors = project.check()
            if args.command == "check":
                if errors:
                    print("\n".join(errors), file=sys.stderr)
                    return 1
                print(f"STAR project is valid: {project.root}")
                return 0
            if errors:
                raise EngineError("Project check failed: " + "; ".join(errors))
            _run_script(
                str(project.root / project.settings.entry_script),
                str(project.root),
                getattr(args, "max_frames", None),
            )
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
    elif args.command == "build":
        from star_engine.project import ProjectService
        try:
            executable = ProjectService().build(args.project, output=args.output)
            print(executable)
        except (EngineError, ModuleNotFoundError) as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
    elif args.command == "clean":
        from star_engine.project import ProjectService
        try:
            removed = ProjectService().clean(args.project)
            for path in removed:
                print(path)
            if not removed:
                print("No build output found.")
            return 0
        except EngineError as exc:
            print(f"star-engine: {exc}", file=sys.stderr)
            return 1
    return 0
