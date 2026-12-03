from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from star_engine.errors import EngineError


@dataclass(frozen=True, slots=True)
class ScriptContext:
    engine: object
    owner: object | None
    project_root: Path
    source_path: Path


class ScriptInstance(ABC):
    @abstractmethod
    def invoke(self, action: str, *arguments: object, required: bool = False) -> object:
        raise NotImplementedError

    @abstractmethod
    def has_action(self, name: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def reload(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError


class ScriptBackend(ABC):
    @property
    @abstractmethod
    def extension(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def load(self, context: ScriptContext) -> ScriptInstance:
        raise NotImplementedError

    @abstractmethod
    def check(self, context: ScriptContext) -> None:
        raise NotImplementedError


class ScriptBackendRegistry:
    def __init__(self) -> None:
        self._backends: dict[str, ScriptBackend] = {}

    def register(self, backend: ScriptBackend) -> None:
        extension = backend.extension.casefold()
        if not extension.startswith("."):
            raise ValueError("backend extension must start with a dot")
        if extension in self._backends:
            raise EngineError(f"Script backend already registered for {extension}")
        self._backends[extension] = backend

    def get(self, path: str | Path) -> ScriptBackend:
        extension = Path(path).suffix.casefold()
        try:
            return self._backends[extension]
        except KeyError as exc:
            raise EngineError(f"No script backend registered for {extension or 'missing extension'}") from exc

    def extensions(self) -> tuple[str, ...]:
        return tuple(sorted(self._backends))


class StarScriptBackend(ScriptBackend):
    @property
    def extension(self) -> str:
        return ".st"

    def load(self, context: ScriptContext):
        relative = context.source_path.relative_to(context.project_root)
        return context.engine.scripting.load(
            relative,
            owner=context.owner,
        )

    def check(self, context: ScriptContext) -> None:
        relative = context.source_path.relative_to(context.project_root)
        context.engine.scripting.compile(relative)
