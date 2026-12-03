from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from star_engine.errors import EngineError


@dataclass(frozen=True, slots=True)
class ProjectSettings:
    name: str
    width: int = 800
    height: int = 600
    target_fps: int = 60
    entry_scene: str = "main"
    entry_script: str = "main.st"
    scripting_language: str = "star"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Project name must be non-empty")
        if type(self.width) is not int or self.width < 1:
            raise ValueError("Project width must be positive")
        if type(self.height) is not int or self.height < 1:
            raise ValueError("Project height must be positive")
        if type(self.target_fps) is not int or not 1 <= self.target_fps <= 1000:
            raise ValueError("Project target FPS must be from 1 to 1000")
        if self.scripting_language not in ("star", "python"):
            raise ValueError("scripting_language must be 'star' or 'python'")

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "target_fps": self.target_fps,
            "entry_scene": self.entry_scene,
            "entry_script": self.entry_script,
            "scripting_language": self.scripting_language,
        }


class GameProject:
    MANIFEST = "star_project.json"

    def __init__(self, root: str | Path, settings: ProjectSettings) -> None:
        self.root = Path(root).expanduser().resolve()
        self.settings = settings

    @classmethod
    def create(
        cls,
        root: str | Path,
        *,
        name: str,
        scripting_language: str = "star",
    ) -> "GameProject":
        target = Path(root).expanduser().resolve()
        if target.exists():
            if not target.is_dir():
                raise EngineError("Project root must be a directory")
        else:
            target.mkdir(parents=True)
        if any(target.iterdir()):
            raise EngineError("Project directory must be empty")
        settings = ProjectSettings(name=name, scripting_language=scripting_language)
        project = cls(target, settings)
        project.save()
        (target / "assets").mkdir()
        (target / "scripts").mkdir()
        (target / "scenes").mkdir()
        if scripting_language == "star":
            entry = "main.st"
            (target / entry).write_text(
                'use host game as game\n'
                'use host graphics as graphics\n'
                'create action on_update(delta_time)\n'
                'do graphics.draw_text("STAR Project", 20, 20, 24, [255, 255, 255])\n'
                'end\n',
                encoding="utf-8",
            )
        else:
            entry = "main.py"
            (target / entry).write_text(
                "def on_update(delta_time):\n"
                '    host.graphics.draw_text("Python Project", 20, 20, 24, [255, 255, 255])\n',
                encoding="utf-8",
            )
        settings = ProjectSettings(
            name=settings.name,
            width=settings.width,
            height=settings.height,
            target_fps=settings.target_fps,
            entry_scene=settings.entry_scene,
            entry_script=entry,
            scripting_language=settings.scripting_language,
        )
        project.settings = settings
        project.save()
        project.save_scene(
            "main",
            {"name": "main", "objects": [], "camera": None, "layers": ["default"]},
        )
        return project

    def save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / self.MANIFEST).write_text(
            json.dumps(self.settings.to_dict(), indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def open(cls, root: str | Path) -> "GameProject":
        target = Path(root).expanduser().resolve()
        manifest = target / cls.MANIFEST
        if not manifest.is_file():
            raise EngineError(f"Not a STAR project: missing {manifest}")
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise EngineError(f"Invalid project manifest: {exc}") from exc
        try:
            settings = ProjectSettings(
                name=data["name"],
                width=data.get("width", 800),
                height=data.get("height", 600),
                target_fps=data.get("target_fps", 60),
                entry_scene=data.get("entry_scene", "main"),
                entry_script=data.get("entry_script", "main.st"),
                scripting_language=data.get("scripting_language", "star"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise EngineError(f"Invalid project settings: {exc}") from exc
        project = cls(target, settings)
        project.check()
        return project

    def check(self) -> list[str]:
        errors: list[str] = []
        if not (self.root / self.MANIFEST).is_file():
            errors.append(f"Missing {self.MANIFEST}")
        entry = self.root / self.settings.entry_script
        if not entry.is_file():
            errors.append(f"Missing entry script: {self.settings.entry_script}")
        elif entry.suffix.casefold() not in (".st", ".py"):
            errors.append("Entry script must use .st or .py")
        scene = self.root / "scenes" / f"{self.settings.entry_scene}.json"
        if not scene.is_file():
            errors.append(f"Missing entry scene: {scene.name}")
        return errors

    def save_scene(self, name: str, data: dict[str, object]) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("scene name must be non-empty")
        (self.root / "scenes").mkdir(parents=True, exist_ok=True)
        path = self.root / "scenes" / f"{name}.json"
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def load_scene(self, name: str) -> dict[str, object]:
        path = self.root / "scenes" / f"{name}.json"
        if not path.is_file():
            raise EngineError(f"Scene does not exist: {name}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise EngineError(f"Invalid scene {name}: {exc}") from exc
        if not isinstance(data, dict) or data.get("name") != name:
            raise EngineError(f"Invalid scene data: {name}")
        return data
